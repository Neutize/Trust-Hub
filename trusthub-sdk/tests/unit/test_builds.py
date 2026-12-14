"""Our own containers install exact, checked versions."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).parents[3]


def test_builds_use_exact_checked_versions():
    """LiteLLM, March and October 2026: whoever installed the newest version got the thief."""
    gateway = (ROOT / "trusthub-gateway/Dockerfile").read_text()
    assert "--require-hashes" in gateway and "gcc" not in gateway
    lock = (ROOT / "trusthub-gateway/requirements.lock").read_text()
    blocks = re.split(r"\n(?=[a-z])", lock)[1:]
    assert len(blocks) > 30 and all("==" in b and "--hash=sha256:" in b for b in blocks)
    for site in ("console", "site", "docs"):
        assert "npm ci --ignore-scripts" in (ROOT / f"trusthub-{site}/Dockerfile").read_text()
        assert '"integrity"' in (ROOT / f"trusthub-{site}/package-lock.json").read_text()
