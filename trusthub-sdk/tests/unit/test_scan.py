"""The scanner finds old cryptography and attacked packages, and says what it cannot see."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from trusthub.cli.main import app
from trusthub.scan import Package, cryptography, installed, packages


@pytest.mark.parametrize(("name", "line", "what"), [
    ("a.py", "key = rsa.generate_private_key(65537, 2048)", "RSA"),
    ("a.java", 'KeyPairGenerator.getInstance("RSA")', "RSA"),
    ("a.php", "openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_RSA])", "RSA"),
    ("a.js", "jwt.sign(data, key, { algorithm: 'RS256' })", "RSA"),
    ("a.js", "jwt.sign(data, key, { algorithm: 'ES256' })", "256-bit elliptic curve"),
    ("a.go", "curve := elliptic.P256()  // P-256", "256-bit elliptic curve"),
    ("a.py", "x25519.X25519PrivateKey.generate()", "256-bit elliptic curve"),
    ("a.conf", "ssl_ecdh_curve secp384r1;", "Other elliptic curve signature"),
    ("a.go", "priv, err := ecdsa.GenerateKey(c, r)", "Other elliptic curve signature"),
    ("a.conf", "ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256;", "Diffie-Hellman key exchange"),
    ("a.conf", "ssl_protocols TLSv1 TLSv1.2;", "Old TLS"),
    ("a.php", "$h = md5($password);", "MD5 or SHA-1"),
    ("a.cs", "var d = TripleDES.Create();", "DES, 3DES or RC4"),
    ("a.pem", "-----BEGIN RSA PRIVATE KEY-----", "Private key in a file"),
])
def test_old_cryptography_is_found(tmp_path, name, line, what):
    (tmp_path / name).write_text("\n" + line, encoding="utf-8")
    assert [(f.file, f.line) for f in cryptography(tmp_path) if f.what == what] == [(name, 2)]


@pytest.mark.parametrize("line", [
    "ML-DSA-65 and SLH-DSA", "ssl_protocols TLSv1.3;", "AES-256-GCM", "sha256(x)", "university",
    "traversal", "node_desk", "ml_kem_768.generate()", "universal", "parsa.b",
])
def test_good_cryptography_and_plain_words_are_not(tmp_path, line):
    (tmp_path / "a.py").write_text(line, encoding="utf-8")
    assert cryptography(tmp_path) == []


def test_other_peoples_code_and_links_are_skipped(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules/a.js").write_text("ES256")
    assert cryptography(tmp_path) == []


LOCK_FILES = {
    "package-lock.json": ('{"packages": {"": {"version": "1"}, "node_modules/@a/b": '
                          '{"version": "1.2.3"}}}', ("npm", "@a/b", "1.2.3")),
    "pnpm-lock.yaml": ("packages:\n\n  '@a/b@1.2.3':\n    resolution: {}\n",
                       ("npm", "@a/b", "1.2.3")),
    "requirements.txt": ("a-b[x]==1.2.3 \\\n  --hash=sha256:00\nother>=2\n",
                         ("PyPI", "a-b", "1.2.3")),
    "composer.lock": ('{"packages": [{"name": "a/b", "version": "v1.2.3"}]}',
                      ("Packagist", "a/b", "1.2.3")),
    "uv.lock": ('[[package]]\nname = "a-b"\nversion = "1.2.3"\n', ("PyPI", "a-b", "1.2.3")),
}


@pytest.mark.parametrize("name", LOCK_FILES)
def test_lock_files_are_read(tmp_path, name):
    text, expected = LOCK_FILES[name]
    (tmp_path / name).write_text(text, encoding="utf-8")
    assert [(p.ecosystem, p.name, p.version) for p in installed(tmp_path)] == [expected]


def test_a_broken_lock_file_is_an_error_not_silence(tmp_path):
    (tmp_path / "package-lock.json").write_text("{")
    with pytest.raises(ValueError, match="package-lock.json"):
        installed(tmp_path)


def test_packages_under_attack_come_first():
    def ask(url, body=None):
        if body:
            return {"results": [{}, {"vulns": [{"id": "GHSA-1"}]}, {"vulns": [{"id": "GHSA-2"}]}]}
        if "cisa" in url:
            return {"vulnerabilities": [{"cveID": "CVE-2"}]}
        return {"aliases": ["CVE-" + url[-1]]}

    found = [Package("npm", n, "1", "f") for n in ("fine", "known", "used")]
    result = packages(found, ask)
    assert [(b.package.name, b.attacked) for b in result] == [("used", True), ("known", False)]


def test_a_short_answer_is_an_error_not_a_clean_result():
    with pytest.raises(ValueError):
        packages([Package("npm", "a", "1", "f")], lambda url, body=None: {"results": []})


def test_command_line(tmp_path):
    (tmp_path / "a.py").write_text("ES256")
    out, cbom = tmp_path / "out.json", tmp_path / "cbom.json"
    result = CliRunner().invoke(
        app, ["scan", str(tmp_path), "--out", str(out), "--cbom", str(cbom)])
    assert result.exit_code == 0 and "256-bit elliptic curve: 1 lines" in result.output
    assert "not checked" in result.output
    assert json.loads(out.read_text())["packages_with_known_weaknesses"] is None
    (part,) = json.loads(cbom.read_text())["components"]
    assert part["type"] == "cryptographic-asset"
    assert part["evidence"]["occurrences"] == [{"location": "a.py", "line": 1}]
    assert json.loads(cbom.read_text())["serialNumber"].startswith("urn:uuid:")


def test_the_parts_list_names_every_locked_package(tmp_path):
    from trusthub.scan import Package, installed, parts_list

    (tmp_path / "requirements.lock").write_text("Some_Package.x==1.2 \\\n    --hash=sha256:00\n")
    (tmp_path / "pnpm-lock.yaml").write_text("packages:\n  '@scope/name@3.0.1':\n    x: y\n")
    found = [*installed(tmp_path), Package("Packagist", "a/b", "1+2", "composer.lock")]
    result = parts_list(found, "my app", "2.0", "2026-12-14T00:00:00+00:00")
    assert [c["purl"] for c in result["components"]] == [
        "pkg:composer/a/b@1%2B2", "pkg:npm/%40scope/name@3.0.1", "pkg:pypi/some-package-x@1.2"]
    assert result["metadata"]["component"]["purl"] == "pkg:generic/my%20app@2.0"
    assert result["dependencies"][0]["dependsOn"] == [c["bom-ref"] for c in result["components"]]
    assert result["compositions"][0]["aggregate"] == "incomplete"
    # GitHub refuses to sign a CycloneDX file without one
    assert result["serialNumber"].startswith("urn:uuid:")


def test_our_own_parts_list_is_complete_for_the_lock_file():
    from pathlib import Path

    from trusthub.scan import installed

    folder = Path(__file__).parents[3] / "trusthub-gateway"
    lines = (folder / "requirements.lock").read_text("utf-8").splitlines()
    assert len(installed(folder)) == sum("==" in line for line in lines) > 20
