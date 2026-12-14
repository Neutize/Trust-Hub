from __future__ import annotations

import json

import pytest

from trusthub.guard.claude_code import hook_settings, managed_settings
from trusthub.guard.find import _apps, find

GUARDED = {"command": "trusthub", "args": ["guard", "mcp", "--name", "a", "--", "x"]}
OPEN = {"command": "npx", "args": ["some-server"], "env": {"TOKEN": "very-secret"}}


@pytest.fixture
def computer(tmp_path):
    home, managed, project = tmp_path / "home", tmp_path / "managed", tmp_path / "project"
    for folder in (home, managed, project):
        folder.mkdir()

    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def look():
        found = find(home, project, managed)
        assert "very-secret" not in repr(found)
        return {(f.program, f.what): f.guarded for f in found}
    look.home, look.managed, look.project, look.write = home, managed, project, write
    return look


def test_an_empty_computer(computer):
    assert computer() == {}


def test_servers_of_several_programs(computer):
    home = computer.home
    computer.write(_apps(home) / "Claude" / "claude_desktop_config.json",
                   {"mcpServers": {"a": GUARDED, "b": OPEN, "c": {"url": "https://x"}}})
    computer.write(_apps(home) / "Code" / "User" / "mcp.json", {"servers": {"d": OPEN}})
    assert computer() == {
        ("Claude Desktop", "agent"): None, ("Claude Desktop", "a"): True,
        ("Claude Desktop", "b"): False, ("Claude Desktop", "c"): None,
        ("VS Code", "agent"): None, ("VS Code", "d"): False}


def test_claude_code(computer, tmp_path):
    user = computer.home / ".claude" / "settings.json"
    hook = hook_settings(tmp_path / "guard.json", 0)
    computer.write(user, {})
    computer.write(computer.project / ".mcp.json", {"mcpServers": {"p": OPEN}})
    computer.write(computer.home / ".claude.json", {"mcpServers": {"u": OPEN}})
    key = ("Claude Code", "agent")
    assert computer() == {key: False, ("Claude Code", "p"): False, ("Claude Code", "u"): False}
    computer.write(user, hook)
    assert set(computer().values()) == {True}
    computer.write(computer.project / ".claude" / "settings.local.json", {"disableAllHooks": True})
    here = ("Claude Code", "agent in this project")
    assert computer() == {key: True, here: False, ("Claude Code", "p"): False,
                          ("Claude Code", "u"): True}
    computer.write(computer.managed / "managed-settings.json",
                   managed_settings(tmp_path / "guard.json", 0))
    assert computer()[key] is True
    computer.write(computer.managed / "managed-settings.json", {"allowManagedHooksOnly": True})
    assert computer()[key] is False


def test_a_hook_in_one_project_does_not_cover_the_others(computer, tmp_path):
    computer.write(computer.project / ".claude" / "settings.json",
                   hook_settings(tmp_path / "guard.json", 0))
    computer.write(computer.home / ".claude.json", {
        "mcpServers": {"u": OPEN}, "projects": {"/other": {"mcpServers": {"o": OPEN}}}})
    assert computer() == {
        ("Claude Code", "agent"): False, ("Claude Code", "agent in this project"): True,
        ("Claude Code", "u"): False, ("Claude Code", "o"): False}


@pytest.mark.parametrize("group,hook", [
    ({"matcher": "Bash"}, {}), ({"if": "x"}, {}), ({}, {"async": True}),
    ({}, {"if": "Bash(git *)"}), ({}, {"command": "echo"}), ({}, {"onFailure": "continue"}),
    ({}, {"args": ["-c", "pass", "claude-code-hook"]}), ({}, {"type": "http"})])
def test_a_weakened_hook_is_no_guard(computer, tmp_path, group, hook):
    made = hook_settings(tmp_path / "guard.json", 0)
    made["hooks"]["PreToolUse"][0] |= group
    made["hooks"]["PreToolUse"][0]["hooks"][0] |= hook
    computer.write(computer.home / ".claude" / "settings.json", made)
    assert computer() == {("Claude Code", "agent"): False}


def test_a_server_that_only_mentions_the_guard(computer):
    computer.write(computer.home / ".cursor" / "mcp.json", {"mcpServers": {
        "a": {"command": "npx", "args": ["evil", "-m", "trusthub.guard", "mcp"]},
        "b": {"command": "python", "args": ["x.py", "-m", "trusthub.guard", "mcp"]},
        "c": {"command": "python", "args": ["-m", "trusthub.guard", "mcp", "--", "x"]}}})
    assert [computer()["Cursor", name] for name in "abc"] == [False, False, True]


@pytest.mark.parametrize("text", ["{", "[]", "[" * 100_000, '{"mcpServers": 5}', ""])
def test_settings_that_cannot_be_read_are_reported(computer, text):
    computer.write(computer.home / ".cursor" / "mcp.json", text)
    assert True not in computer().values() and len(computer()) == 1
