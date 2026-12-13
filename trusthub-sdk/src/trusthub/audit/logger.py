"""Hash-chained audit logger.

Creates a tamper-evident append-only log where each entry contains
the SHA3-256 hash of the previous entry. Stored in SQLite.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from trusthub.audit.models import AuditEntry
from trusthub.constants import DEFAULT_AUDIT_DB, DEFAULT_KEYSTORE_DIR, GENESIS_HASH


class AuditLogger:
    """Hash-chained append-only audit log."""

    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_AUDIT_DB
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    entry_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    agent_did TEXT NOT NULL,
                    peer_did TEXT,
                    action TEXT NOT NULL,
                    action_hash TEXT NOT NULL,
                    result TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    metadata_json TEXT,
                    sequence INTEGER NOT NULL
                )
            """)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self._path))

    def _get_last_hash(self) -> str:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT entry_hash FROM audit_log ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
        return row[0] if row else GENESIS_HASH

    def _get_next_sequence(self) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT MAX(sequence) FROM audit_log"
            ).fetchone()
        return (row[0] or 0) + 1

    @staticmethod
    def _compute_entry_hash(previous_hash: str, entry_bytes: bytes) -> str:
        return hashlib.sha3_256(
            previous_hash.encode("utf-8") + entry_bytes
        ).hexdigest()

    @staticmethod
    def _compute_action_hash(action_payload: bytes) -> str:
        return hashlib.sha3_256(action_payload).hexdigest()

    def log(
        self,
        agent_did: str,
        action: str,
        result: Literal["success", "failure", "error"] = "success",
        peer_did: str | None = None,
        action_payload: bytes | None = None,
        metadata: dict | None = None,
    ) -> AuditEntry:
        """Append an entry to the audit chain.

        Args:
            agent_did: The DID of the acting agent.
            action: Description of the action (e.g., "sign", "tool_call:payment").
            result: Outcome of the action.
            peer_did: The DID of the peer (if applicable).
            action_payload: Raw action data to hash (if any).
            metadata: Additional context.

        Returns:
            The created AuditEntry.
        """
        entry_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        previous_hash = self._get_last_hash()
        action_hash = self._compute_action_hash(
            action_payload or action.encode("utf-8")
        )
        sequence = self._get_next_sequence()

        # Compute entry hash from canonical representation
        canonical = json.dumps(
            {
                "entry_id": entry_id,
                "timestamp": now.isoformat(),
                "agent_did": agent_did,
                "peer_did": peer_did,
                "action": action,
                "action_hash": action_hash,
                "result": result,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        entry_hash = self._compute_entry_hash(previous_hash, canonical)

        entry = AuditEntry(
            entry_id=entry_id,
            timestamp=now,
            agent_did=agent_did,
            peer_did=peer_did,
            action=action,
            action_hash=action_hash,
            result=result,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
            metadata=metadata,
        )

        meta_json = json.dumps(metadata) if metadata else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_log
                (entry_id, timestamp, agent_did, peer_did, action, action_hash,
                 result, previous_hash, entry_hash, metadata_json, sequence)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.entry_id,
                    entry.timestamp.isoformat(),
                    entry.agent_did,
                    entry.peer_did,
                    entry.action,
                    entry.action_hash,
                    entry.result,
                    entry.previous_hash,
                    entry.entry_hash,
                    meta_json,
                    sequence,
                ),
            )

        return entry

    def query(
        self,
        agent_did: str | None = None,
        action: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Query the audit log with filters."""
        query = "SELECT * FROM audit_log WHERE 1=1"
        params: list = []

        if agent_did:
            query += " AND agent_did = ?"
            params.append(agent_did)
        if action:
            query += " AND action = ?"
            params.append(action)
        if start:
            query += " AND timestamp >= ?"
            params.append(start.isoformat())
        if end:
            query += " AND timestamp <= ?"
            params.append(end.isoformat())

        query += " ORDER BY sequence ASC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        entries = []
        for row in rows:
            meta = json.loads(row[9]) if row[9] else None
            entries.append(
                AuditEntry(
                    entry_id=row[0],
                    timestamp=datetime.fromisoformat(row[1]),
                    agent_did=row[2],
                    peer_did=row[3],
                    action=row[4],
                    action_hash=row[5],
                    result=row[6],
                    previous_hash=row[7],
                    entry_hash=row[8],
                    metadata=meta,
                )
            )
        return entries

    def count(self) -> int:
        """Return total number of audit entries."""
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
