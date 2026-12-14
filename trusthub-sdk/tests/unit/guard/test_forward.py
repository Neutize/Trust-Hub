from __future__ import annotations

import json

from typer.testing import CliRunner

from trusthub.cli.main import app


def test_the_record_reaches_a_siem_with_a_key_that_can_do_nothing_else(gateway, tmp_path):
    gateway.rule("shell:ls", "run")
    point = gateway.checkpoint()
    for command in ("ls", "rm"):
        point.ask("run", f"shell:{command}", {})
    key = gateway.new_key(scope="record")
    (tmp_path / "key").write_text(f"{key}\n")
    out = tmp_path / "events.jsonl"
    words = ["forward", str(out), "--url", gateway.url, "--key-file", str(tmp_path / "key")]
    got = CliRunner().invoke(app, words)
    assert got.exit_code == 0, got.output
    assert "0 new entries" in CliRunner().invoke(app, words).output
    events = [json.loads(line) for line in out.read_text().splitlines()]
    assert [e["severity_id"] for e in events if e["api"]["operation"] == "run"] == [1, 3]
    for method, path, body in (
        ("GET", "/console/policy/rules", None), ("GET", "/console/aarts/approvals", None),
        ("POST", "/console/aarts/check", {}), ("POST", "/console/billing/keys", {"name": "x"}),
        ("GET", "/console/billing/keys", None), ("DELETE", "/console/adr/quarantine/x", None)):
        assert gateway.status(method, path, body, key) == 403, path
