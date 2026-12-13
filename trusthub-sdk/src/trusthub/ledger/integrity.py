"""Ledger chain and Merkle integrity verification.

Walks the ledger chain to verify hash links and builds Merkle trees
for efficient inclusion proofs. Mirrors audit/integrity.py pattern.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from trusthub.constants import DEFAULT_KEYSTORE_DIR, DEFAULT_LEDGER_DB, GENESIS_HASH
from trusthub.exceptions import LedgerIntegrityError, InvalidMerkleProofError
from trusthub.ledger.merkle import MerkleTree
from trusthub.ledger.models import MerkleProof


def verify_ledger_chain(path: Path | None = None) -> tuple[bool, int]:
    """Verify the integrity of the entire ledger hash chain.

    Args:
        path: Path to the ledger database. Uses default if None.

    Returns:
        Tuple of (is_valid, entry_count).

    Raises:
        LedgerIntegrityError: If tampering is detected.
    """
    if path is None:
        path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_LEDGER_DB

    conn = sqlite3.connect(str(path))
    rows = conn.execute(
        """
        SELECT entry_id, entry_type, timestamp, issuer_did, subject_did,
               payload_hash, previous_hash, entry_hash, sequence, payload_json
        FROM ledger_entries ORDER BY sequence ASC
        """
    ).fetchall()
    conn.close()

    if not rows:
        return True, 0

    expected_prev_hash = GENESIS_HASH

    for i, row in enumerate(rows):
        (entry_id, entry_type, timestamp, issuer_did, subject_did,
         payload_hash, previous_hash, entry_hash, sequence, payload_json) = row

        # The chain covers the payload's hash, so the payload has to be checked against it
        if hashlib.sha3_256(payload_json.encode("utf-8")).hexdigest() != payload_hash:
            raise LedgerIntegrityError(f"Payload changed at entry {i} (id={entry_id})")

        if previous_hash != expected_prev_hash:
            raise LedgerIntegrityError(
                f"Chain broken at entry {i} (id={entry_id}): "
                f"expected previous_hash={expected_prev_hash}, got {previous_hash}"
            )

        canonical = json.dumps(
            {
                "entry_id": entry_id,
                "entry_type": entry_type,
                "timestamp": timestamp,
                "issuer_did": issuer_did,
                "subject_did": subject_did,
                "payload_hash": payload_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        recomputed = hashlib.sha3_256(
            expected_prev_hash.encode("utf-8") + canonical
        ).hexdigest()

        if recomputed != entry_hash:
            raise LedgerIntegrityError(
                f"Hash mismatch at entry {i} (id={entry_id}): "
                f"computed={recomputed}, stored={entry_hash}"
            )

        expected_prev_hash = entry_hash

    return True, len(rows)


def build_merkle_root(path: Path | None = None) -> str:
    """Build a Merkle root from all ledger entry hashes.

    Args:
        path: Path to the ledger database.

    Returns:
        The Merkle root hash, or empty string if no entries.
    """
    if path is None:
        path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_LEDGER_DB

    conn = sqlite3.connect(str(path))
    rows = conn.execute(
        "SELECT entry_hash FROM ledger_entries ORDER BY sequence ASC"
    ).fetchall()
    conn.close()

    if not rows:
        return ""

    hashes = [row[0] for row in rows]
    tree = MerkleTree(hashes)
    return tree.root_hash


def generate_inclusion_proof(
    path: Path | None = None, entry_id: str = ""
) -> MerkleProof:
    """Generate a Merkle inclusion proof for a specific ledger entry.

    Args:
        path: Path to the ledger database.
        entry_id: The entry ID to generate a proof for.

    Returns:
        A MerkleProof for the entry.

    Raises:
        LedgerIntegrityError: If the entry is not found.
    """
    if path is None:
        path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_LEDGER_DB

    conn = sqlite3.connect(str(path))
    rows = conn.execute(
        "SELECT entry_id, entry_hash FROM ledger_entries ORDER BY sequence ASC"
    ).fetchall()
    conn.close()

    ids = [row[0] for row in rows]
    hashes = [row[1] for row in rows]

    if entry_id not in ids:
        raise LedgerIntegrityError(f"Entry not found in ledger: {entry_id}")

    leaf_index = ids.index(entry_id)
    tree = MerkleTree(hashes)
    return tree.get_proof(leaf_index)


def verify_inclusion_proof(proof: MerkleProof) -> bool:
    """Verify a standalone Merkle inclusion proof.

    Args:
        proof: The MerkleProof to verify.

    Returns:
        True if valid.

    Raises:
        InvalidMerkleProofError: If the proof is invalid.
    """
    if not MerkleTree.verify_proof(proof):
        raise InvalidMerkleProofError("Merkle inclusion proof is invalid")
    return True
