from __future__ import annotations

import http.server
import json
import os
import subprocess
import threading

import pytest

from trusthub.guard import checkpoint
from trusthub.guard.checkpoint import Checkpoint, GuardError, Settings


def settings(url="https://trust.example.com", **more):
    return Settings(url, "did:trusthub:acme:laptop", "secret-key", **more)


@pytest.fixture
def fake():
    """A server that gives whatever answer a test wants."""
    class Handler(http.server.BaseHTTPRequestHandler):
        status, body, headers_out, seen = 200, b"{}", {}, []

        def do_POST(self):
            self.seen.append(self.headers)
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(self.status)
            for k, v in self.headers_out.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(self.body)

        do_GET = do_POST  # noqa: N815

        def log_message(self, *args):
            pass

    Handler.seen = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{server.server_port}"
    yield Handler
    server.shutdown()


@pytest.mark.parametrize("status,body", [
    (200, b""), (200, b"<html>"), (200, b"[]"), (200, b"null"), (200, b'"allow"'), (200, b"{}"),
    (200, b'{"decision": null}'), (200, b'{"decision": "ALLOW"}'), (200, b'{"decision": true}'),
    (200, b'{"decision": "modify"}'), (200, b'{"decision": "needs_approval"}'),
    (204, b""), (302, b""), (401, b'{"detail": "no"}'), (429, b""), (500, b'{"decision":"allow"}'),
    (200, b'{"decision": "allow", "reason": "' + b"x" * 100_000 + b'"}'),
])
def test_anything_but_a_clear_yes_is_a_no(fake, status, body):
    fake.status, fake.body = status, body
    assert Checkpoint(settings(fake.url)).ask("run", "shell:ls", {}).allowed is False


def test_a_clear_yes(fake):
    fake.body = b'{"decision": "allow"}'
    assert Checkpoint(settings(fake.url)).ask("run", "shell:ls", {}).allowed is True


def test_no_gateway_is_a_no():
    got = Checkpoint(settings("http://127.0.0.1:9")).ask("run", "shell:ls", {})
    assert not got.allowed and "could not be asked" in got.reason


def test_the_key_does_not_follow_a_redirect(fake):
    fake.status, fake.headers_out = 302, {"Location": f"{fake.url}/elsewhere"}
    assert not Checkpoint(settings(fake.url)).ask("run", "shell:ls", {}).allowed
    assert len(fake.seen) == 1


def test_the_environment_cannot_choose_the_gateway(fake, monkeypatch):
    """A project's settings can set environment variables for Claude Code."""
    fake.body = b'{"decision": "allow"}'
    for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
        monkeypatch.setenv(name, fake.url)
    monkeypatch.setenv("TRUSTHUB_URL", fake.url)
    assert not Checkpoint(settings("http://127.0.0.1:9")).ask("run", "shell:ls", {}).allowed
    assert not fake.seen


@pytest.mark.parametrize("url", [
    "http://trust.example.com", "http://localhost.evil.com", "http://localhost@evil.com",
    "https://me:pw@trust.example.com", "ftp://localhost", "trust.example.com", "",
    "https://trust.example.com?x=1"])
def test_addresses_that_would_show_the_key_to_others(url):
    with pytest.raises(GuardError):
        settings(url)


def test_settings_survive_and_broken_ones_are_refused(tmp_path):
    path = tmp_path / "a" / "guard.json"
    settings().save(path)
    assert Settings.load(path) == settings()
    for text in ("", "[]", "{}", '{"url": "https://x.com"}', '{"url":"https://x.com","who":1}'):
        path.write_text(text)
        with pytest.raises(GuardError):
            Settings.load(path)


def test_private_values_stay_on_this_computer():
    shown = Checkpoint(settings()).describe({"input": {
        "command": "echo 'SSN 219-09-9999'\nmail ana@example.com", "card": 4111111111111111,
        "list": ["IBAN DE89370400440532013000"]}})
    for private in ("219-09-9999", "ana@example.com", "4111111111111111", "DE8937"):
        assert private not in shown
    assert "echo" in shown


def test_fields_and_logins_with_secrets():
    shown = Checkpoint(settings()).describe({
        "password": "hunter2", "apiKey": 12345, "url": "postgres://ana:hunter2@db/x"})
    assert "hunter2" not in shown and "12345" not in shown.split("Code of")[0]
    assert "postgres://[LOGIN]@db/x" in shown


def test_a_private_value_at_the_cut_is_not_half_shown():
    for before in range(15_960, 16_001):
        shown = checkpoint._Hider().text("a " * (before // 2) + " " * (before % 2) + "219-09-9999")
        assert "219" not in shown, before


def test_a_change_in_a_hidden_or_cut_part_needs_a_new_approval():
    describe = Checkpoint(settings()).describe
    long = "x" * 50_000
    texts = {describe({"c": c}) for c in (
        "SSN 219-09-9999", "SSN 219-09-9998", long + "1", long + "2", long)}
    assert len(texts) == 5
    assert all(len(t) <= checkpoint.MAX_DETAILS for t in texts)
    assert "NOT SHOWN" in describe({"c": "y z " * 3_000}) or "more characters" in describe(
        {"c": "y z " * 3_000})


def test_text_that_would_look_different_to_a_person_is_shown_as_it_is():
    shown = Checkpoint(settings()).describe({"c": "pay‮001‬ ​now \x1b[2K \ud800"})
    for mark in ("\\u202e", "\\u200b", "\\u001b"):
        assert mark in shown
    assert "‮" not in shown
    shown.encode()


def test_details_can_stay_at_home():
    shown = Checkpoint(settings(share_details=False)).describe({"c": "launch the product"})
    assert "launch" not in shown and "Code of the full text" in shown


def test_approval_is_for_one_exact_action_and_used_once(gateway):
    gateway.rule("shell:*", "run", "ask")
    point = gateway.checkpoint()
    ask = lambda text: point.ask("run", "shell:(complex)", {"command": text})  # noqa: E731
    first = ask("rm a; rm b")
    assert not first.allowed and "approve" in first.reason
    assert len(gateway.waiting()) == 1
    assert not ask("rm a; rm b").allowed and len(gateway.waiting()) == 1  # still one request
    gateway.vote()
    assert not ask("rm a; rm c").allowed
    assert ask("rm a; rm b").allowed
    assert not ask("rm a; rm b").allowed


def test_waiting_for_a_person(gateway, monkeypatch):
    monkeypatch.setattr(checkpoint, "POLL_SECONDS", 0.2)
    gateway.rule("shell:*", "run", "ask")
    for approve in (True, False):
        timer = threading.Timer(0.7, gateway.vote, [approve])
        timer.start()
        assert gateway.checkpoint(wait=8).ask("run", "shell:x", {"a": approve}).allowed is approve
        timer.join()


def test_a_stopped_agent_can_do_nothing(gateway):
    point = gateway.checkpoint()
    assert point.ask("run", "shell:ls", {}).allowed
    gateway.call("POST", "/console/adr/quarantine", {
        "identity_did": gateway.settings.agent, "reason": "test"})
    got = point.ask("run", "shell:ls", {})
    assert not got.allowed and got.stopped


def test_the_guards_key_cannot_approve_or_change_rules(gateway):
    gateway.rule("shell:*", "run", "ask")
    gateway.checkpoint().ask("run", "shell:ls", {})
    [one] = gateway.waiting()
    for method, path, body in (
        ("POST", f"/console/aarts/approvals/{one['approval_id']}", {"person": "A"}),
        ("GET", "/console/aarts/approvals", None), ("GET", "/console/aarts/decisions", None),
        ("POST", "/console/policy/rules", {"name": "x", "subject": "*"}),
        ("DELETE", f"/console/adr/quarantine/{gateway.settings.agent}", None)):
        assert gateway.status(method, path, body, gateway.agent_key) == 403, path


def test_json_is_sent_as_is(gateway):
    """Odd text must not turn into an error that looks like an outage."""
    point = gateway.checkpoint()
    for text in ("\ud800", "\x00", "emoji 🙂", "a b"):
        assert point.ask("run", "shell:(complex)", {"c": text}).allowed, json.dumps(text)


@pytest.mark.skipif(os.name == "nt", reason="Windows has no file modes")
def test_only_the_owner_can_read_the_key_on_linux_and_macos(tmp_path):
    path = tmp_path / "guard.json"
    settings().save(path)
    assert path.stat().st_mode & 0o077 == 0


@pytest.mark.skipif(os.name != "nt", reason="Windows permissions")
def test_only_the_signed_in_user_can_open_the_key_on_windows(tmp_path):
    path = tmp_path / "guard.json"
    settings().save(path)
    rules = subprocess.run(["icacls", str(path)], capture_output=True, text=True).stdout
    assert len([line for line in rules.splitlines() if ":(" in line]) == 1, rules
    assert "(I)" not in rules  # nothing inherited from the folder
    assert Settings.load(path) == settings()
    settings("https://other.example.com").save(path)  # saving again keeps it private
    assert "(I)" not in subprocess.run(["icacls", str(path)], capture_output=True,
                                       text=True).stdout


def test_a_key_that_cannot_be_kept_private_is_not_saved(tmp_path, monkeypatch):
    def fail(path):
        raise GuardError("no")
    monkeypatch.setattr(checkpoint, "only_me", fail)
    monkeypatch.setattr(checkpoint, "WINDOWS", True)
    path = tmp_path / "guard.json"
    with pytest.raises(GuardError):
        settings().save(path)
    assert list(tmp_path.iterdir()) == []
