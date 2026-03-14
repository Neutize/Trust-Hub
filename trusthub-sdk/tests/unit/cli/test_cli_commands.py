"""Tests that all CLI commands register correctly."""

from typer.testing import CliRunner

from trusthub.cli.main import app

runner = CliRunner()


class TestCLICommands:
    def test_version_command(self):
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "Trust Hub SDK" in result.output

    def test_did_group_exists(self):
        result = runner.invoke(app, ["did", "--help"])
        assert result.exit_code == 0

    def test_key_group_exists(self):
        result = runner.invoke(app, ["key", "--help"])
        assert result.exit_code == 0

    def test_sign_group_exists(self):
        result = runner.invoke(app, ["sign", "--help"])
        assert result.exit_code == 0

    def test_audit_group_exists(self):
        result = runner.invoke(app, ["audit", "--help"])
        assert result.exit_code == 0

    def test_ledger_group_exists(self):
        result = runner.invoke(app, ["ledger", "--help"])
        assert result.exit_code == 0

    def test_console_group_exists(self):
        result = runner.invoke(app, ["console", "--help"])
        assert result.exit_code == 0

    def test_credential_group_exists(self):
        result = runner.invoke(app, ["credential", "--help"])
        assert result.exit_code == 0

    def test_federation_group_exists(self):
        result = runner.invoke(app, ["federation", "--help"])
        assert result.exit_code == 0

    def test_mcp_group_exists(self):
        result = runner.invoke(app, ["mcp", "--help"])
        assert result.exit_code == 0
