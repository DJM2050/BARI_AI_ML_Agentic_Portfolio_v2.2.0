"""Durable mapping between remote A2A task IDs and BARI task IDs."""
from __future__ import annotations

import re
import sqlite3
from typing import Protocol
from urllib.parse import urlsplit

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class TaskCorrelationConflict(RuntimeError):
    """A remote task ID is already bound to a different BARI task."""


class TaskCorrelationStore(Protocol):
    def bind(self, remote_task_id: str, bari_task_id: str, agent_origin: str) -> None: ...
    def resolve(self, remote_task_id: str, agent_origin: str) -> str | None: ...


class SQLiteTaskCorrelationStore:
    """Single-host durable correlation ledger; multi-host use needs shared SQL storage."""

    def __init__(self, database_path: str):
        if not isinstance(database_path, str) or not database_path.strip() or database_path == ":memory:":
            raise ValueError("database_path must be a persistent SQLite file path")
        self.database_path = database_path
        with sqlite3.connect(self.database_path, timeout=5) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS a2a_task_correlations ("
                "agent_origin TEXT NOT NULL, remote_task_id TEXT NOT NULL, "
                "bari_task_id TEXT NOT NULL, PRIMARY KEY(agent_origin, remote_task_id))"
            )

    @staticmethod
    def _validate(remote_task_id: str, bari_task_id: str, agent_origin: str) -> None:
        if not isinstance(remote_task_id, str) or not _ID.fullmatch(remote_task_id):
            raise ValueError("remote_task_id is invalid")
        if not isinstance(bari_task_id, str) or not _ID.fullmatch(bari_task_id):
            raise ValueError("bari_task_id is invalid")
        parts = urlsplit(agent_origin) if isinstance(agent_origin, str) else None
        if parts is None or parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            raise ValueError("agent_origin must be an HTTPS origin")
        if parts.path not in ("", "/") or parts.query or parts.fragment:
            raise ValueError("agent_origin must not contain a path, query or fragment")

    def bind(self, remote_task_id: str, bari_task_id: str, agent_origin: str) -> None:
        self._validate(remote_task_id, bari_task_id, agent_origin)
        with sqlite3.connect(self.database_path, timeout=5) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT bari_task_id FROM a2a_task_correlations "
                "WHERE agent_origin = ? AND remote_task_id = ?",
                (agent_origin.rstrip("/"), remote_task_id),
            ).fetchone()
            if row is not None:
                if row[0] != bari_task_id:
                    raise TaskCorrelationConflict("remote A2A task is already bound to another BARI task")
                return
            connection.execute(
                "INSERT INTO a2a_task_correlations(agent_origin, remote_task_id, bari_task_id) "
                "VALUES (?, ?, ?)",
                (agent_origin.rstrip("/"), remote_task_id, bari_task_id),
            )

    def resolve(self, remote_task_id: str, agent_origin: str) -> str | None:
        self._validate(remote_task_id, remote_task_id, agent_origin)
        with sqlite3.connect(self.database_path, timeout=5) as connection:
            row = connection.execute(
                "SELECT bari_task_id FROM a2a_task_correlations "
                "WHERE agent_origin = ? AND remote_task_id = ?",
                (agent_origin.rstrip("/"), remote_task_id),
            ).fetchone()
        return None if row is None else str(row[0])
