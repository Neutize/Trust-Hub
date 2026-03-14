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
               action_hash, result, previous_hash, entry_hash, sequence
        FROM audit_log ORDER BY sequence ASC
        """
    ).fetchall()
    conn.close()

    if not rows:
        return True, 0

    expected_prev_hash = GENESIS_HASH

    for i, row in enumerate(rows):
        entry_id, timestamp, agent_did, peer_did, action, action_hash, result, previous_hash, entry_hash, sequence = row

        # Verify chain link
        if previous_hash != expected_prev_hash:
            raise ChainIntegrityError(
                f"Chain broken at entry {i} (id={entry_id}): "
                f"expected previous_hash={expected_prev_hash}, got {previous_hash}"
            )

        # Recompute entry hash
        canonical = json.dumps(
            {
                "entry_id": entry_id,
                "timestamp": timestamp,
                "agent_did": agent_did,
                "peer_did": peer_did,
                "action": action,
                "action_hash": action_hash,
                "result": result,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        recomputed_hash = hashlib.sha3_256(
            expected_prev_hash.encode("utf-8") + canonical
        ).hexdigest()

        if recomputed_hash != entry_hash:
            raise ChainIntegrityError(
                f"Hash mismatch at entry {i} (id={entry_id}): "
                f"computed={recomputed_hash}, stored={entry_hash}"
            )

        expected_prev_hash = entry_hash

    return True, len(rows)
