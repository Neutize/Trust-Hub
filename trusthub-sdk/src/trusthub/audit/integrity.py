"""Audit chain integrity verification.

Walks the entire audit chain and verifies each hash link to detect tampering.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from trusthub.constants import DEFAULT_AUDIT_DB, DEFAULT_KEYSTORE_DIR, GENESIS_HASH
from trusthub.exceptions import ChainIntegrityError


def _hash(previous_hash: str, facts: dict) -> str:
    canonical = json.dumps(facts, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha3_256(previous_hash.encode("utf-8") + canonical).hexdigest()


def verify_audit_chain(path: Path | None = None) -> tuple[bool, int]:
    """Verify the integrity of the entire audit chain.

    Args:
        path: Path to the audit database. Uses default if None.

    Returns:
        Tuple of (is_valid, entry_count).

    Raises:
        ChainIntegrityError: If tampering is detected.
    """
    if path is None:
        path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_AUDIT_DB

    conn = sqlite3.connect(str(path))
    rows = conn.execute(
        """
        SELECT entry_id, timestamp, agent_did, peer_did, action,
               action_hash, result, previous_hash, entry_hash, metadata_json
        FROM audit_log ORDER BY sequence ASC
        """
    ).fetchall()
    conn.close()

    if not rows:
        return True, 0

    expected_prev_hash = GENESIS_HASH
    details_covered = False  # entries from before 2026-12-13 did not cover their details

    for i, row in enumerate(rows):
        entry_id, timestamp, agent_did, peer_did, action, action_hash, result, previous_hash, entry_hash, metadata_json = row

        # Verify chain link
        if previous_hash != expected_prev_hash:
            raise ChainIntegrityError(
                f"Chain broken at entry {i} (id={entry_id}): "
                f"expected previous_hash={expected_prev_hash}, got {previous_hash}"
            )

        # Recompute entry hash
        facts = {
            "entry_id": entry_id,
            "timestamp": timestamp,
            "agent_did": agent_did,
            "peer_did": peer_did,
            "action": action,
            "action_hash": action_hash,
            "result": result,
        }
        recomputed_hash = _hash(expected_prev_hash, facts)
        if metadata_json:
            with_details = _hash(expected_prev_hash, {**facts, "metadata_json": metadata_json})
            if with_details == entry_hash or details_covered:
                recomputed_hash, details_covered = with_details, True

        if recomputed_hash != entry_hash:
            raise ChainIntegrityError(
                f"Hash mismatch at entry {i} (id={entry_id}): "
                f"computed={recomputed_hash}, stored={entry_hash}"
            )

        expected_prev_hash = entry_hash

    return True, len(rows)
