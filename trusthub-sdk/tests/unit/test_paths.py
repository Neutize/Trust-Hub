"""Databases can be opened with a plain string, as the examples in the README do."""

import pytest

from trusthub.adr import BehaviorMonitor
from trusthub.audit.logger import AuditLogger
from trusthub.beacon.store import BeaconStore
from trusthub.ledger.store import LedgerStore


@pytest.mark.parametrize("store", [BehaviorMonitor, AuditLogger, BeaconStore, LedgerStore])
def test_path_as_text(store, tmp_path):
    store(str(tmp_path / "new" / "x.db"))
    assert (tmp_path / "new" / "x.db").exists()
