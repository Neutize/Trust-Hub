"""A dict and a list that also write to an SQLite file, for small sets of settings and records."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Hashable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter


class _Table:
    def __init__(self, path: Path, name: str, value_type: Any) -> None:
        self._path, self._name, self._type = path, name, TypeAdapter(value_type)
        with self._open() as db:
            db.execute("CREATE TABLE IF NOT EXISTS saved"
                       " (name TEXT, key TEXT, value BLOB NOT NULL, PRIMARY KEY (name, key))")

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(str(self._path))) as db, db:
            yield db

    def rows(self) -> list[tuple[Hashable, Any]]:
        with self._open() as db:
            rows = db.execute("SELECT key, value FROM saved WHERE name = ? ORDER BY rowid",
                              (self._name,)).fetchall()
        keys = (json.loads(key) for key, _ in rows)
        return [(tuple(key) if isinstance(key, list) else key, self._type.validate_json(value))
                for key, (_, value) in zip(keys, rows)]

    def write(self, key: Hashable, value: Any) -> None:
        with self._open() as db:
            db.execute("INSERT INTO saved VALUES (?, ?, ?)"
                       " ON CONFLICT (name, key) DO UPDATE SET value = excluded.value",
                       (self._name, json.dumps(key), self._type.dump_json(value)))

    def delete(self, key: Hashable) -> None:
        with self._open() as db:
            db.execute("DELETE FROM saved WHERE name = ? AND key = ?",
                       (self._name, json.dumps(key)))


class SavedDict(dict):
    """Only ``d[key] = value`` and ``d.pop(key)`` are saved. Changing a value in place is not."""

    def __init__(self, path: Path, name: str, value_type: Any) -> None:
        self._table = _Table(path, name, value_type)
        super().__init__(self._table.rows())

    def __setitem__(self, key: Hashable, value: Any) -> None:
        self._table.write(key, value)
        super().__setitem__(key, value)

    def pop(self, key: Hashable, *default: Any) -> Any:
        self._table.delete(key)
        return super().pop(key, *default)


class SavedList(list):
    """Only ``append`` is saved."""

    def __init__(self, path: Path, name: str, value_type: Any) -> None:
        self._table = _Table(path, name, value_type)
        super().__init__(value for _, value in self._table.rows())

    def append(self, value: Any) -> None:
        self._table.write(len(self), value)
        super().append(value)


def saved_dict(path: Path | None, name: str, value_type: Any) -> dict:
    """A dict kept in ``path``, or only in memory without one."""
    return SavedDict(path, name, value_type) if path else {}


def saved_list(path: Path | None, name: str, value_type: Any) -> list:
    """A list kept in ``path``, or only in memory without one."""
    return SavedList(path, name, value_type) if path else []
