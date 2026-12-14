"""Without the module, nothing may claim to run on it. CI tests the image that has it."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from trusthub.cli.main import app
from trusthub.constants import MLKEMLevel
from trusthub.crypto import fips
from trusthub.crypto.kem import PQCKeyExchange


def test_an_ordinary_installation_is_not_called_validated():
    if not fips.problems():
        pytest.skip("this machine runs on the FIPS module")
    with pytest.raises(fips.FipsError, match="Not running on the validated"):
        fips.require()
    result = CliRunner().invoke(app, ["fips"])
    assert result.exit_code == 1 and "NOT VALIDATED" in result.output


def test_code_outside_the_module_is_refused_in_fips_mode(monkeypatch):
    PQCKeyExchange(MLKEMLevel.LEVEL_1).generate_keypair()
    monkeypatch.setattr(fips, "active", lambda: True)
    with pytest.raises(Exception, match="not part of the FIPS module"):
        PQCKeyExchange(MLKEMLevel.LEVEL_1).generate_keypair()
