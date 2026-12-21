"""Authenticated BARI callback envelope for A2A task notifications.

This is a BARI-specific webhook extension, not an A2A-standard signature format.
Production replay protection requires an atomic, shared, durable store.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import re
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Protocol
from .a2a import map_a2a_state

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_HEX_SHA256 = re.compile(r"^sha256=[0-9a-f]{64}$")

class CallbackVerificationError(ValueError):
    """Callback failed authentication or safety validation."""

class ReplayStore(Protocol):
    def claim(self, event_id: str, expires_at: int) -> bool:
        """Atomically claim an event ID; False means already claimed."""
        ...


class SQLiteCallbackReplayStore:
    """Single-host durable replay ledger; use shared transactional storage for multi-host."""

    def __init__(self, database_path: str):
        if not isinstance(database_path, str) or not database_path.strip() or database_path == ":memory:":
            raise ValueError("database_path must be a persistent SQLite file path")
        self.database_path = database_path
        with sqlite3.connect(self.database_path, timeout=5) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS a2a_callback_replays "
                "(event_id TEXT PRIMARY KEY, expires_at INTEGER NOT NULL)"
            )

    def claim(self, event_id: str, expires_at: int) -> bool:
        """Atomically claim a globally unique event ID until its freshness window expires."""
        if not isinstance(event_id, str) or not _ID.fullmatch(event_id):
            raise ValueError("event_id is invalid")
        if not isinstance(expires_at, int):
            raise ValueError("expires_at must be an integer timestamp")
        now = int(time.time())
        with sqlite3.connect(self.database_path, timeout=5) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DELETE FROM a2a_callback_replays WHERE expires_at < ?", (now,))
            cursor = connection.execute(
                "INSERT OR IGNORE INTO a2a_callback_replays(event_id, expires_at) VALUES (?, ?)",
                (event_id, expires_at),
            )
            return cursor.rowcount == 1


@dataclass(frozen=True)
class VerifiedA2ACallback:
    event_id: str
    remote_task_id: str
    bari_task_id: str
    remote_state: str
    bari_status: str
    terminal: bool
    requires_local_authorization: bool

def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def callback_signature(secret: bytes, timestamp: str, raw_body: bytes) -> str:
    """BARI extension signature: HMAC-SHA256(secret, timestamp + '.' + raw body)."""
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("callback secret must contain at least 32 bytes")
    signed = timestamp.encode("ascii") + b"." + raw_body
    return "sha256=" + hmac.new(secret, signed, hashlib.sha256).hexdigest()

def verify_bari_a2a_callback(
    raw_body: bytes, *, timestamp_header: str, signature_header: str,
    secret: bytes, replay_store: ReplayStore, expected_remote_task_id: str,
    expected_bari_task_id: str, now: int | None = None,
    tolerance_seconds: int = 300,
) -> VerifiedA2ACallback:
    """Verify BARI callback signature, freshness, task binding and event uniqueness."""
    if not isinstance(raw_body, bytes) or not raw_body or len(raw_body) > 65_536:
        raise CallbackVerificationError("callback body must contain 1-65536 bytes")
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise CallbackVerificationError("callback secret is not configured securely")
    if not isinstance(timestamp_header, str) or not timestamp_header.isascii() or not timestamp_header.isdigit():
        raise CallbackVerificationError("callback timestamp is malformed")
    if not isinstance(signature_header, str) or not _HEX_SHA256.fullmatch(signature_header):
        raise CallbackVerificationError("callback signature is malformed")
    if not 1 <= tolerance_seconds <= 900:
        raise ValueError("tolerance_seconds must be between 1 and 900")
    current = int(time.time()) if now is None else now
    timestamp = int(timestamp_header)
    if abs(current - timestamp) > tolerance_seconds:
        raise CallbackVerificationError("callback timestamp is outside the accepted window")
    expected_signature = callback_signature(secret, timestamp_header, raw_body)
    if not hmac.compare_digest(expected_signature, signature_header):
        raise CallbackVerificationError("callback signature verification failed")
    try:
        payload: Any = json.loads(raw_body.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise CallbackVerificationError("callback body is not valid strict UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise CallbackVerificationError("callback envelope must be an object")
    required = {"schema_version", "event_id", "task_id", "bari_task_id", "state"}
    if set(payload) != required or payload.get("schema_version") != "1.0":
        raise CallbackVerificationError("callback envelope schema is invalid")
    event_id, remote_task_id, bari_task_id, state = (
        payload.get("event_id"), payload.get("task_id"), payload.get("bari_task_id"), payload.get("state")
    )
    for label, value in (("event_id", event_id), ("task_id", remote_task_id), ("bari_task_id", bari_task_id)):
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise CallbackVerificationError(f"callback {label} is invalid")
    if not isinstance(state, str):
        raise CallbackVerificationError("callback state is invalid")
    if remote_task_id != expected_remote_task_id or bari_task_id != expected_bari_task_id:
        raise CallbackVerificationError("callback task correlation does not match the expected BARI task")
    try:
        mapped = map_a2a_state(state)
    except (TypeError, ValueError) as exc:
        raise CallbackVerificationError("callback contains an unsupported A2A task state") from exc
    try:
        claimed = replay_store.claim(event_id, timestamp + tolerance_seconds)
    except Exception as exc:
        raise CallbackVerificationError("callback replay store is unavailable") from exc
    if claimed is not True:
        raise CallbackVerificationError("callback event was already processed or could not be claimed")
    return VerifiedA2ACallback(
        event_id, remote_task_id, bari_task_id, state, mapped.bari_status,
        mapped.terminal, mapped.requires_local_authorization
    )
