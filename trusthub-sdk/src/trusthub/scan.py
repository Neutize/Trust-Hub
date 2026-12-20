"""Find old cryptography and packages that are known to be attacked.

Two checks of a source folder:

* ``cryptography``: places that use public-key methods a large quantum computer could break
  (RSA, elliptic curves, Diffie-Hellman), and methods that are weak already. It works offline.
* ``packages``: exact versions in lock files, compared with osv.dev and CISA's list of
  weaknesses that are being used in attacks. It sends package names and versions to osv.dev.

It reads text and looks for names, so it misses cryptography inside compiled files, services
and devices, and it can point at a harmless mention. It is a start for an inventory, not proof.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import quote

SKIPPED = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", "dist", "build",
           "vendor", "target", ".tox", "site-packages"}
SOURCE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".kt", ".go", ".rs", ".rb",
          ".php", ".cs", ".c", ".h", ".cc", ".cpp", ".hpp", ".swift", ".scala", ".sh", ".ps1",
          ".yaml", ".yml", ".toml", ".ini", ".conf", ".cfg", ".tf", ".json", ".xml", ".pem",
          ".crt", ".properties", ".sql"}
LOCKS = {"package-lock.json", "pnpm-lock.yaml", "requirements.txt", "requirements.lock",
         "composer.lock", "poetry.lock", "uv.lock"}
MAX_FILE = 2 * 1024 * 1024

_BREAKABLE = "A large quantum computer could break it"
_FIRST = "Move these first: browsers drop certificate authorities with P-256 in early 2027"
_WEAK = "Weak today"
# (what, why, what to use instead, how it looks)
_METHODS: list[tuple[str, str, str, re.Pattern[str]]] = [
    (what, why, instead, re.compile(looks))
    for what, why, instead, looks in (
        ("RSA", _BREAKABLE, "ML-KEM to exchange keys, ML-DSA to sign",
         r"\bRSA\b|\brsa[._-]|\bgenrsa\b|\b[RP]S(?:256|384|512)\b|ssh-rsa|['\"]rsa['\"]"
         r"|OPENSSL_KEYTYPE_RSA|RSACryptoServiceProvider|KeyPairGenerator\.getInstance\(\"RSA"),
        ("256-bit elliptic curve", _FIRST, "ML-DSA to sign, X25519MLKEM768 to exchange keys",
         r"\bP-?256\b|\bES256K?\b|\b[Ee][Dd]25519\b|\bEdDSA\b|\b[Xx]25519\b|\bcurve25519\b"
         r"|\b(?i:secp256[rk]1)\b|\bprime256v1\b"),
        ("Other elliptic curve signature", _BREAKABLE, "ML-DSA, or both together while you move",
         r"\bECDSA\b|\becdsa\b|\bES(?:384|512)\b|\b(?i:secp(?:384|521)r1)\b|\bP-(?:384|521)\b"),
        ("Diffie-Hellman key exchange", _BREAKABLE, "ML-KEM, or both together while you move",
         r"\bECDHE?\b|\becdhe?\b|\bDiffie-?Hellman\b|\bcreateDiffieHellman\b"
         r"|\bcreateECDH\b|\bDHE-"),
        ("DSA", _WEAK, "ML-DSA", r"(?<![-\w])DSA(?![-\w])|ssh-dss"),
        ("MD5 or SHA-1", _WEAK, "SHA-256 or SHA-3",
         r"\b[Mm][Dd]5\b|\bmd5_file\b|\b(?:SHA-?1|sha1)\b"),
        ("DES, 3DES or RC4", _WEAK, "AES-256-GCM",
         r"\b3DES\b|\bDESede\b|\bTripleDES\b|\bRC4\b|\bDES/(?:ECB|CBC)\b|\bdes-ede3\b|\barcfour\b"),
        ("Old TLS", _WEAK, "TLS 1.3 with a post-quantum key exchange",
         r"\bTLSv1(?:\.[01])?\b(?!\.)|\bSSLv[23]\b|\bTLSv1_1?\b|\bTLS1_[01]\b"),
    )
]
_SEPARATE_KEY = re.compile(r"-----BEGIN (RSA|EC|DSA|OPENSSH|ENCRYPTED)? ?PRIVATE KEY-----")


@dataclass(frozen=True)
class Found:
    file: str
    line: int
    what: str
    why: str
    instead: str


@dataclass(frozen=True)
class Package:
    ecosystem: str
    name: str
    version: str
    file: str


@dataclass(frozen=True)
class BadPackage:
    package: Package
    ids: tuple[str, ...]
    attacked: bool  # on CISA's list of weaknesses used in attacks


def _files(folder: Path) -> Iterator[Path]:
    for where, folders, names in os.walk(folder, followlinks=False):
        folders[:] = sorted(f for f in folders if f not in SKIPPED)
        for name in sorted(names):
            path = Path(where, name)
            if not path.is_symlink() and path.is_file() and path.stat().st_size <= MAX_FILE * 10:
                yield path


def cryptography(folder: str | Path) -> list[Found]:
    """Where the code, settings and certificates name old cryptography. One per line and kind."""
    folder = Path(folder)
    found = []
    for path in _files(folder):
        too_big = path.stat().st_size > MAX_FILE
        if path.suffix.lower() not in SOURCE or path.name in LOCKS or too_big:
            continue
        name = path.relative_to(folder).as_posix()
        for number, line in enumerate(path.read_text("utf-8", errors="replace").splitlines(), 1):
            if _SEPARATE_KEY.search(line):
                found.append(Found(name, number, "Private key in a file", "Anyone with the file "
                                   "has the key", "Move it to a key store and replace it"))
                continue
            for what, why, instead, looks in _METHODS:
                if looks.search(line[:2_000]):
                    found.append(Found(name, number, what, why, instead))
    return found


_PRIMITIVES = {
    "RSA": "pke", "256-bit elliptic curve": "other", "Other elliptic curve signature": "signature",
    "Diffie-Hellman key exchange": "key-agree", "DSA": "signature", "MD5 or SHA-1": "hash",
    "DES, 3DES or RC4": "other",
}


def bill_of_materials(found: list[Found]) -> dict:
    """The cryptography that was found, as a CycloneDX 1.6 file other tools can read."""
    places: dict[str, list[dict]] = {}
    for f in found:
        places.setdefault(f.what, []).append({"location": f.file, "line": f.line})
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "components": [
            {"type": "cryptographic-asset", "name": what, "bom-ref": f"crypto/{n}",
             "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {
                 "primitive": _PRIMITIVES[what], "nistQuantumSecurityLevel": 0}},
             "evidence": {"occurrences": places[what]}}
            for n, what in enumerate(sorted(places)) if what in _PRIMITIVES
        ],
    }


def installed(folder: str | Path) -> list[Package]:
    """Exact package versions from the lock files in a folder."""
    folder = Path(folder)
    result = set()
    for path in _files(folder):
        if path.name not in LOCKS:
            continue
        text, name = path.read_text("utf-8", errors="replace"), path.relative_to(folder).as_posix()
        try:
            for ecosystem, package, version in _read_lock(path.name, text):
                result.add(Package(ecosystem, package, version, name))
        except (ValueError, AttributeError, TypeError) as e:
            raise ValueError(f"Could not read {name}") from e
    return sorted(result, key=lambda p: (p.file, p.name, p.version))


_TYPES = {"npm": "npm", "PyPI": "pypi", "Packagist": "composer"}


def parts_list(found: list[Package], name: str, version: str, at: str) -> dict:
    """The packages in the lock files as a software bill of materials, CycloneDX 1.6.

    Marked incomplete: lock files do not name what the operating system brings, and they may
    list packages that are only used for tests.
    """
    root = f"pkg:generic/{quote(name, safe='')}@{quote(version, safe='')}"
    files: dict[str, tuple[Package, list[str]]] = {}
    for p in found:
        plain = re.sub(r"[-_.]+", "-", p.name).lower() if p.ecosystem == "PyPI" else p.name
        url = f"pkg:{_TYPES[p.ecosystem]}/{quote(plain, safe='/')}@{quote(p.version, safe='')}"
        files.setdefault(url, (p, []))[1].append(p.file)
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "metadata": {
            "timestamp": at, "authors": [{"name": name}],
            "tools": {"components": [{"type": "application", "name": "trusthub scan"}]},
            "component": {"type": "application", "name": name, "version": version,
                          "bom-ref": root, "purl": root},
        },
        "components": [
            {"type": "library", "name": p.name, "version": p.version, "bom-ref": url, "purl": url,
             "evidence": {"occurrences": [{"location": f} for f in where]}}
            for url, (p, where) in sorted(files.items())
        ],
        "dependencies": [{"ref": root, "dependsOn": sorted(files)}],
        "compositions": [{"aggregate": "incomplete", "assemblies": [root]}],
    }


def _read_lock(kind: str, text: str) -> Iterator[tuple[str, str, str]]:
    if kind == "package-lock.json":
        for where, entry in json.loads(text).get("packages", {}).items():
            if "node_modules/" in where and entry.get("version"):
                yield "npm", entry.get("name") or where.split("node_modules/")[-1], entry["version"]
    elif kind == "pnpm-lock.yaml":
        for m in re.finditer(r"^  '?(@?[^@'\s]+)@(\d[^:'(\s]*)'?:", text, re.M):
            yield "npm", m[1], m[2]
    elif kind == "composer.lock":
        lock = json.loads(text)
        for entry in lock.get("packages", []) + lock.get("packages-dev", []):
            yield "Packagist", entry["name"], entry["version"].removeprefix("v")
    elif kind in ("poetry.lock", "uv.lock"):
        for m in re.finditer(r'\[\[package\]\]\s*name = "([^"]+)"\s*version = "([^"]+)"', text):
            yield "PyPI", m[1], m[2]
    else:
        for m in re.finditer(r"^([A-Za-z0-9][\w.-]*)(?:\[[^\]]*\])?==([^\s;\\#]+)", text, re.M):
            yield "PyPI", m[1], m[2]


OSV = "https://api.osv.dev/v1/"
CISA = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def _ask(url: str, body: dict | None = None) -> dict:
    import httpx

    response = httpx.request("POST" if body else "GET", url, json=body, timeout=60)
    response.raise_for_status()
    return response.json()


def packages(
    found: list[Package], ask: Callable[..., dict] = _ask
) -> list[BadPackage]:
    """Which packages have known weaknesses. The ones used in attacks come first."""
    hits: list[tuple[Package, list[str]]] = []
    for start in range(0, len(found), 500):
        part = found[start : start + 500]
        answers = ask(OSV + "querybatch", {"queries": [
            {"package": {"ecosystem": p.ecosystem, "name": p.name}, "version": p.version}
            for p in part]})["results"]
        if len(answers) != len(part):
            raise ValueError("osv.dev did not answer for every package")
        hits += [(p, [v["id"] for v in a["vulns"]])
                 for p, a in zip(part, answers, strict=True) if a.get("vulns")]
    if not hits:
        return []
    attacked = {v["cveID"] for v in ask(CISA)["vulnerabilities"]}
    names = {i: {i, *ask(OSV + "vulns/" + i).get("aliases", [])} for _, ids in hits for i in ids}
    result = [
        BadPackage(p, tuple(sorted(ids)), any(names[i] & attacked for i in ids)) for p, ids in hits
    ]
    return sorted(result, key=lambda b: (not b.attacked, b.package.name))


def report(folder: str | Path, online: bool = False) -> dict:
    """Everything as plain data, to keep as a first inventory."""
    crypto, locked = cryptography(folder), installed(folder)
    return {
        "cryptography": [asdict(f) for f in crypto],
        "packages_found": len(locked),
        "packages_with_known_weaknesses": [asdict(b) for b in packages(locked)] if online else None,
        "limits": "Finds names in text files. It cannot see compiled code, services or devices.",
    }
