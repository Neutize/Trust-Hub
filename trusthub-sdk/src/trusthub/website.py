"""Is a website ready for the end of P-256, and for quantum computers?

It opens two ordinary connections to the site, the way a browser does, and reads what the site
shows everyone: its certificates, and whether it agrees to the post-quantum key exchange
X25519MLKEM768. Only check sites you run, or have a reason to ask about.

The dates are those known on 14 December 2026, from Microsoft's Trusted Root Program and
https://blog.cloudflare.com/pq-your-domain/
"""

from __future__ import annotations

import os
import re
import socket
import ssl
import struct
from dataclasses import dataclass

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec

X25519MLKEM768 = 0x11EC
# How a server says "send me a key for this group first" (RFC 8446, section 4.1.3)
_RETRY = bytes.fromhex("cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c")
_HOST = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", re.I)


@dataclass(frozen=True)
class Website:
    host: str
    old_authorities: tuple[str, ...]  # authorities in the chain that sign with a P-256 key
    old_root: bool  # and one of them is the root itself
    old_own_key: bool
    post_quantum: bool

    def lines(self) -> list[str]:
        if self.old_authorities:
            windows = "Windows stops trusting it on 23 February 2027, and " if self.old_root else ""
            first = (f"CERTIFICATE: needs a new one. {windows}Chrome stops trusting it on 15 March "
                     f"2027, because of a P-256 authority: {', '.join(self.old_authorities)}. If a "
                     "provider renews it for you, ask for the date")
        else:
            first = "Certificate: no P-256 authority in the chain"
        if self.old_own_key:
            first += ". The site's own key is P-256. Browsers still accept that, for now"
        second = (
            "Key exchange: post-quantum (X25519MLKEM768)" if self.post_quantum else
            "KEY EXCHANGE: not post-quantum. Traffic recorded today could be read later"
        )
        return [first, second]


def check_website(host: str, port: int = 443, timeout: float = 15) -> Website:
    if not _HOST.fullmatch(host) or len(host) > 253:
        raise ValueError("Give a plain host name, such as www.example.com")
    own, *authorities = _chain(host, port, timeout)
    return Website(
        host,
        tuple(_name(c) for c in authorities if _is_p256(c)),
        bool(authorities) and _is_p256(authorities[-1]),
        _is_p256(own),
        _offers(host, port, timeout, X25519MLKEM768),
    )


def _chain(host: str, port: int, timeout: float) -> list[x509.Certificate]:
    """The site's certificate and every authority above it, up to the trusted root."""
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with (
        socket.create_connection((host, port), timeout) as raw,
        context.wrap_socket(raw, server_hostname=host) as connection,
    ):
        if hasattr(connection, "get_verified_chain"):  # Python 3.13 and newer
            return [x509.load_der_x509_certificate(c) for c in connection.get_verified_chain()]
        return [
            x509.load_pem_x509_certificate(c.public_bytes().encode())
            for c in connection._sslobj.get_verified_chain()  # type: ignore[attr-defined]
        ]


def _is_p256(certificate: x509.Certificate) -> bool:
    key = certificate.public_key()
    return isinstance(key, ec.EllipticCurvePublicKey) and isinstance(key.curve, ec.SECP256R1)


def _name(certificate: x509.Certificate) -> str:
    names = certificate.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    return str(names[0].value) if names else certificate.subject.rfc4514_string()


def _part(kind: int, data: bytes) -> bytes:
    return struct.pack(">HH", kind, len(data)) + data


def _hello(host: str, group: int) -> bytes:
    """A TLS 1.3 greeting that offers one key exchange, without a key for it yet."""
    name = host.encode()
    parts = b"".join((
        _part(0, struct.pack(">HBH", len(name) + 3, 0, len(name)) + name),
        _part(10, struct.pack(">HH", 2, group)),
        _part(13, bytes.fromhex("0012040308040401050308050501080606010503")),
        _part(43, bytes.fromhex("020304")),
        _part(51, bytes.fromhex("0000")),
    ))
    body = (
        b"\x03\x03" + os.urandom(32) + b"\x20" + os.urandom(32)
        + bytes.fromhex("0006130113021303") + b"\x01\x00" + struct.pack(">H", len(parts)) + parts
    )
    message = b"\x01" + len(body).to_bytes(3, "big") + body
    return b"\x16\x03\x01" + struct.pack(">H", len(message)) + message


def _offers(host: str, port: int, timeout: float, group: int) -> bool:
    """Whether the site asks to go on with this key exchange, or refuses."""
    with socket.create_connection((host, port), timeout) as connection:
        connection.sendall(_hello(host, group))
        head = _read(connection, 5)
        if len(head) < 5:
            return False
        answer = _read(connection, int.from_bytes(head[3:5], "big"))
    wants = _part(51, struct.pack(">H", group))
    return head[0] == 0x16 and answer[:1] == b"\x02" and answer[6:38] == _RETRY and wants in answer


def _read(connection: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        try:
            piece = connection.recv(size - len(data))
        except ConnectionError:
            break
        if not piece:
            break
        data += piece
    return data
