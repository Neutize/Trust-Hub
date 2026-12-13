"""Hash-chained ledger store.

Append-only trust ledger backed by SQLite. Each entry contains
the SHA3-256 hash of the previous entry, forming a tamper-evident chain.
Follows the same pattern as audit/logger.py.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from collections.abc import Callable
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from trusthub.constants import (
    DEFAULT_KEYSTORE_DIR,
    DEFAULT_LEDGER_DB,
    GENESIS_HASH,
    LedgerEntryType,
)
from trusthub.exceptions import LedgerEntryNotFoundError
from trusthub.ledger.models import LedgerEntry


def signed_statement(entry_hash: str) -> bytes:
    """What is signed for an entry. The hash covers its content, time and all earlier entries."""
    return b"trusthub-ledger-entry:" + entry_hash.encode("ascii")


class LedgerStore:
    """Hash-chained append-only trust ledger."""

    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_LEDGER_DB
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ledger_entries (
                    entry_id TEXT PRIMARY KEY,
                    entry_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    issuer_did TEXT NOT NULL,
                    subject_did TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    signature TEXT NOT NULL,
                    sequence INTEGER NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS ledger_sequence ON ledger_entries (sequence)")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self._path), timeout=30)

    def _get_last_hash(self) -> str:
        with closing(self._connect()) as conn:
            return self._last(conn)[0]

    @staticmethod
    def _last(conn: sqlite3.Connection) -> tuple[str, int]:
        row = conn.execute(
            "SELECT entry_hash, sequence FROM ledger_entries ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        return row or (GENESIS_HASH, 0)

    @staticmethod
    def _compute_payload_hash(payload_json: str) -> str:
        return hashlib.sha3_256(payload_json.encode("utf-8")).hexdigest()

    @staticmethod
    def _compute_entry_hash(previous_hash: str, canonical: bytes) -> str:
        return hashlib.sha3_256(
            previous_hash.encode("utf-8") + canonical
        ).hexdigest()

    def append(
        self,
        entry_type: LedgerEntryType,
        issuer_did: str,
        subject_did: str,
        payload: dict,
        signature: str = "",
        sign: Callable[[bytes], bytes] | None = None,
    ) -> LedgerEntry:
        """Append an entry to the ledger chain.

        Args:
            entry_type: Type of ledger entry.
            issuer_did: DID of the entity creating this entry.
            subject_did: DID of the subject of this entry.
            payload: JSON-serializable payload data.
            signature: PQC signature over the payload (hex string).
            sign: Signs the entry's hash instead, so that the signature also covers when the
                entry was made and everything before it. It must not use the ledger's file.

        Returns:
            The created LedgerEntry.
        """
        entry_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        payload_hash = self._compute_payload_hash(payload_json)

        canonical = json.dumps(
            {
                "entry_id": entry_id,
                "entry_type": entry_type.value,
                "timestamp": now.isoformat(),
                "issuer_did": issuer_did,
                "subject_did": subject_did,
                "payload_hash": payload_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        with closing(self._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")  # two writers must not continue from the same entry
            previous_hash, last = self._last(conn)
            entry_hash = self._compute_entry_hash(previous_hash, canonical)
            entry = LedgerEntry(
                entry_id=entry_id,
                entry_type=entry_type,
                timestamp=now,
                issuer_did=issuer_did,
                subject_did=subject_did,
                payload_json=payload_json,
                payload_hash=payload_hash,
                previous_hash=previous_hash,
                entry_hash=entry_hash,
                signature=sign(signed_statement(entry_hash)).hex() if sign else signature,
                sequence=last + 1,
            )
            conn.execute(
                """
                INSERT INTO ledger_entries
                (entry_id, entry_type, timestamp, issuer_did, subject_did,
                 payload_json, payload_hash, previous_hash, entry_hash,
                 signature, sequence)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.entry_id,
                    entry.entry_type.value,
                    entry.timestamp.isoformat(),
                    entry.issuer_did,
                    entry.subject_did,
                    entry.payload_json,
                    entry.payload_hash,
                    entry.previous_hash,
                    entry.entry_hash,
                    entry.signature,
                    entry.sequence,
                ),
            )

        return entry

    def get(self, entry_id: str) -> LedgerEntry:
        """Get a ledger entry by ID."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM ledger_entries WHERE entry_id = ?", (entry_id,)
            ).fetchone()
        if row is None:
            raise LedgerEntryNotFoundError(f"Entry not found: {entry_id}")
        return self._row_to_entry(row)

    def query(
        self,
        issuer_did: str | None = None,
        subject_did: str | None = None,
        entry_type: LedgerEntryType | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
    ) -> list[LedgerEntry]:
        """Query ledger entries with filters."""
        sql = "SELECT * FROM ledger_entries WHERE 1=1"
        params: list = []

        if issuer_did:
            sql += " AND issuer_did = ?"
            params.append(issuer_did)
        if subject_did:
            sql += " AND subject_did = ?"
            params.append(subject_did)
        if entry_type:
            sql += " AND entry_type = ?"
            params.append(entry_type.value)
        if start:
            sql += " AND timestamp >= ?"
            params.append(start.isoformat())
        if end:
            sql += " AND timestamp <= ?"
            params.append(end.isoformat())

        sql += " ORDER BY sequence ASC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        return [self._row_to_entry(row) for row in rows]

    def count(self, entry_type: LedgerEntryType | None = None) -> int:
        """Return total number of ledger entries, optionally filtered by type."""
        if entry_type:
            sql = "SELECT COUNT(*) FROM ledger_entries WHERE entry_type = ?"
            params = (entry_type.value,)
        else:
            sql = "SELECT COUNT(*) FROM ledger_entries"
            params = ()
        with self._connect() as conn:
            return conn.execute(sql, params).fetchone()[0]

    def get_latest_hash(self) -> str:
        """Return the hash of the latest entry, or GENESIS_HASH if empty."""
        return self._get_last_hash()

    def get_all_hashes(self) -> list[str]:
        """Return all entry hashes in sequence order."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT entry_hash FROM ledger_entries ORDER BY sequence ASC"
            ).fetchall()
        return [row[0] for row in rows]

    @staticmethod
    def _row_to_entry(row: tuple) -> LedgerEntry:
        return LedgerEntry(
            entry_id=row[0],
            entry_type=LedgerEntryType(row[1]),
            timestamp=datetime.fromisoformat(row[2]),
            issuer_did=row[3],
            subject_did=row[4],
            payload_json=row[5],
            payload_hash=row[6],
            previous_hash=row[7],
            entry_hash=row[8],
            signature=row[9],
            sequence=row[10],
        )
