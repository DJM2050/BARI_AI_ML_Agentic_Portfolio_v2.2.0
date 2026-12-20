"""SQLite-backed tenant-scoped idempotency ledger for workflow intake."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from typing import Any


class IdempotencyConflict(ValueError):
    """Same idempotency key was reused with a different canonical request."""


@dataclass(frozen=True)
class IdempotencyResult:
    disposition: str
    response: dict[str, Any]


class SQLiteIdempotencyStore:
    """Atomic single-database deduplication suitable for a local gateway service.

    Uses SQLite WAL and BEGIN IMMEDIATE so concurrent workers sharing this
    database cannot both create a first response for the same key. For
    multi-host deployments, replace with a managed transactional store.
    """

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS idempotency_records (
                    idempotency_key TEXT PRIMARY KEY,
                    request_fingerprint TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=10000")
        return connection

    def put_once(
        self,
        idempotency_key: str,
        request_fingerprint: str,
        response: dict[str, Any],
    ) -> IdempotencyResult:
        if not isinstance(idempotency_key, str) or len(idempotency_key) != 64:
            raise ValueError("idempotency_key must be a SHA-256 hex digest")
        if not isinstance(request_fingerprint, str) or len(request_fingerprint) != 64:
            raise ValueError("request_fingerprint must be a SHA-256 hex digest")
        if not isinstance(response, dict):
            raise ValueError("response must be a JSON object")
        response_json = json.dumps(response, sort_keys=True, separators=(",", ":"))
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if row is not None:
                connection.execute("COMMIT")
                if row["request_fingerprint"] != request_fingerprint:
                    raise IdempotencyConflict("idempotency key already exists with a different request fingerprint")
                return IdempotencyResult("replay", json.loads(row["response_json"]))
            connection.execute(
                "INSERT INTO idempotency_records (idempotency_key, request_fingerprint, response_json) VALUES (?, ?, ?)",
                (idempotency_key, request_fingerprint, response_json),
            )
            connection.execute("COMMIT")
            return IdempotencyResult("created", json.loads(response_json))
