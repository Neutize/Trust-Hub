"""Run on the OpenSSL FIPS provider 3.5.9, NIST certificate 5586 (FIPS 140-3, level 1).

``trusthub-gateway/Dockerfile.fips`` builds that module from the validated source and switches it
on for ``cryptography`` and for Python's ``hashlib``. ``problems`` checks at start that both use it.

What this means: signatures (ML-DSA, ECDSA P-384), key exchange (ML-KEM-768 and 1024) and hashes
run in a validated module. What it does not mean:

* Trust Hub itself is not validated.
* AES-GCM runs in the module, but not as an approved service: we give it the nonce, and the rules
  want the module to make it. An assessor may not accept data encrypted this way.
* Encryption keys and codes are random numbers from the operating system, not from the module.
* The way ``transport.handshake`` mixes its two secrets is ours, not a NIST method.
"""

from __future__ import annotations

import _hashlib
import ctypes
import hashlib

from cryptography.hazmat.bindings._rust import openssl as _openssl
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem, x25519

from trusthub.exceptions import TrustHubError

VALIDATED = "3.5.9"
CERTIFICATE = "https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5586"


class FipsError(TrustHubError):
    """Something would run outside the validated module."""


def active() -> bool:
    """Whether ``cryptography`` only uses a FIPS provider."""
    return bool(_openssl.is_fips_enabled())


def refuse_outside_module(what: str) -> None:
    """Call before using code that is not in the module."""
    if active():
        raise FipsError(f"{what} is not part of the FIPS module")


class _Param(ctypes.Structure):
    _fields_ = [("key", ctypes.c_char_p), ("type", ctypes.c_uint), ("data", ctypes.c_void_p),
                ("size", ctypes.c_size_t), ("returned", ctypes.c_size_t)]


def module_version() -> str | None:
    """The version the loaded module gives itself, or None if it cannot be loaded."""
    try:
        lib = ctypes.CDLL("libcrypto.so.3")
    except OSError:
        return None
    lib.OSSL_PROVIDER_load.restype = ctypes.c_void_p
    lib.OSSL_PROVIDER_load.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.OSSL_PROVIDER_get_params.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Param)]
    provider = lib.OSSL_PROVIDER_load(None, b"fips")
    if not provider:
        return None
    text = ctypes.c_char_p()
    utf8_pointer = 6
    wanted = (_Param * 2)(
        _Param(b"version", utf8_pointer, ctypes.addressof(text), 0, 0), _Param(None, 0, None, 0, 0))
    if lib.OSSL_PROVIDER_get_params(provider, wanted) != 1 or not text.value:
        return None
    return text.value.decode()


def problems() -> list[str]:
    """Why this process is not running on the validated module. Empty if it is."""
    found = []
    version = module_version()
    if version != VALIDATED:
        found.append(f"The FIPS module is {version or 'not loaded'}, not {VALIDATED}")
    if not active():
        found.append("cryptography does not use a FIPS provider")
    # Algorithms the module does not offer have to fail, or something else is answering
    for use in (lambda: hashes.Hash(hashes.MD5()), x25519.X25519PrivateKey.generate):
        try:
            use()
        except Exception:  # which error depends on the OpenSSL version
            continue
        found.append("cryptography still offers algorithms outside the module")
    # Python has copies of these hashes of its own, and uses them if OpenSSL has none
    if not _hashlib.get_fips_mode() or any(
        type(make()).__module__ != "_hashlib" for make in (hashlib.sha256, hashlib.sha3_256)
    ):
        found.append("hashlib does not use a FIPS provider")
    try:
        key = mldsa.MLDSA65PrivateKey.generate()
        key.public_key().verify(key.sign(b"test"), b"test")
        kem = mlkem.MLKEM768PrivateKey.generate()
        secret, sealed = kem.public_key().encapsulate()
        if kem.decapsulate(sealed) != secret:
            found.append("ML-KEM does not work")
    except Exception as e:  # any failure here means it cannot be used
        found.append(f"ML-DSA or ML-KEM does not work: {type(e).__name__}")
    return list(dict.fromkeys(found))


def require() -> None:
    """Stop the program unless it runs on the validated module."""
    found = problems()
    if found:
        raise FipsError("Not running on the validated FIPS module. " + ". ".join(found))
