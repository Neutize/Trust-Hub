"""The website check, against made-up certificates and servers on this computer."""

from __future__ import annotations

import datetime
import socket
import struct
import threading

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from typer.testing import CliRunner

from trusthub import website
from trusthub.cli.main import app

HRR = website._RETRY


def certificate(name, key):
    who = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
    start = datetime.datetime(2026, 1, 1)
    return (
        x509.CertificateBuilder().subject_name(who).issuer_name(who).public_key(key.public_key())
        .serial_number(1).not_valid_before(start)
        .not_valid_after(start + datetime.timedelta(days=9)).sign(key, hashes.SHA256())
    )


OLD = certificate("old", ec.generate_private_key(ec.SECP256R1()))
NEW = certificate("new", ec.generate_private_key(ec.SECP384R1()))
RSA = certificate("rsa", rsa.generate_private_key(65537, 2048))


def check(monkeypatch, chain, quantum=True):
    monkeypatch.setattr(website, "_chain", lambda *a: chain)
    monkeypatch.setattr(website, "_offers", lambda *a: quantum)
    return website.check_website("www.example.com")


def test_an_old_authority_is_reported(monkeypatch):
    result = check(monkeypatch, [RSA, OLD, NEW])
    assert result.old_authorities == ("old",) and not result.old_root
    assert "Chrome" in result.lines()[0] and "Windows" not in result.lines()[0]


def test_an_old_root_also_affects_windows(monkeypatch):
    result = check(monkeypatch, [RSA, NEW, OLD])
    assert result.old_root and "23 February 2027" in result.lines()[0]


def test_an_old_key_of_the_site_itself_is_only_mentioned(monkeypatch):
    result = check(monkeypatch, [OLD, NEW, RSA])
    assert not result.old_authorities and "for now" in result.lines()[0]


def test_a_site_without_the_new_key_exchange_is_reported(monkeypatch):
    assert "not post-quantum" in check(monkeypatch, [RSA, RSA], quantum=False).lines()[1]
    assert CliRunner().invoke(app, ["site", "www.example.com"]).exit_code == 1


@pytest.mark.parametrize("host", ["", "localhost", "https://a.com", "a.com/x", "a..com", "-a.com",
                                  "a.com\r\nx", "127.0.0.1:80", "a" * 300 + ".com"])
def test_only_plain_host_names(host):
    with pytest.raises(ValueError):
        website.check_website(host)


def answer(data: bytes) -> bool:
    """What we make of a server that answers our greeting with this."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        def serve():
            connection, _ = server.accept()
            with connection:
                greeting = connection.recv(4096)
                assert greeting[:1] == b"\x16" and greeting.count(b"www.example.com") == 1
                connection.sendall(data)

        thread = threading.Thread(target=serve)
        thread.start()
        try:
            return _offers(server.getsockname()[1])
        finally:
            thread.join()


def _offers(port):
    import unittest.mock

    real = socket.create_connection
    with unittest.mock.patch.object(
        website.socket, "create_connection", lambda address, timeout: real(("127.0.0.1", port), 5)
    ):
        return website._offers("www.example.com", port, 5, website.X25519MLKEM768)


def server_hello(random: bytes, group: int) -> bytes:
    parts = website._part(43, b"\x03\x04") + website._part(51, struct.pack(">H", group))
    body = b"\x03\x03" + random + b"\x00\x13\x01\x00" + struct.pack(">H", len(parts)) + parts
    message = b"\x02" + len(body).to_bytes(3, "big") + body
    return b"\x16\x03\x03" + struct.pack(">H", len(message)) + message


@pytest.mark.parametrize(("data", "expected"), [
    (server_hello(HRR, 0x11EC), True),
    (server_hello(HRR, 0x001D), False),
    (server_hello(b"x" * 32, 0x11EC), False),
    (bytes.fromhex("15030300020228"), False),  # refused
    (b"", False),
    (b"HTTP/1.1 400 Bad Request\r\n\r\n", False),
    (server_hello(HRR, 0x11EC)[:30], False),
])
def test_how_a_server_answers(data, expected):
    assert answer(data) is expected
