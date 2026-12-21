"""Verifier for standard A2A 1.0 HTTP push-notification payloads.

This module validates an incoming webhook request at the application boundary.
It is framework-neutral: deployment code must enforce HTTPS, request-size limits,
network policy, and secret rotation before calling this verifier.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, replace
from .a2a_callbacks import ReplayStore
from .a2a_stream import A2AStreamError, A2AStreamEvent, parse_sse_json_data, parse_stream_response


class A2APushVerificationError(ValueError):
    """A2A push notification failed authentication or validation."""


@dataclass(frozen=True)
class VerifiedA2APush:
    event_id: str
    event: A2AStreamEvent


def verify_a2a_push_notification(
    raw_body: bytes,
    *,
    authorization_header: str,
    content_type: str,
    expected_bearer_token: str,
    replay_store: ReplayStore,
    expected_remote_task_id: str,
    expected_bari_task_id: str,
    now: int | None = None,
    replay_ttl_seconds: int = 604_800,
) -> VerifiedA2APush:
    """Authenticate, correlate, validate and deduplicate one A2A StreamResponse.

    A2A push notifications do not define a universal event ID or timestamp.
    The replay key is therefore SHA-256 over the exact authenticated body and
    task identity. This provides bounded-window duplicate suppression, not a
    cryptographic signature or a substitute for TLS and source authentication.
    """
    if not isinstance(raw_body, bytes) or not raw_body or len(raw_body) > 1_000_000:
        raise A2APushVerificationError("push body must contain 1-1000000 bytes")
    if not isinstance(expected_bearer_token, str) or not expected_bearer_token.isascii() or len(expected_bearer_token) < 32:
        raise A2APushVerificationError("push bearer credential is not configured securely")
    if not isinstance(authorization_header, str) or not authorization_header.isascii():
        raise A2APushVerificationError("push authorization header is missing or malformed")
    scheme, separator, credential = authorization_header.partition(" ")
    if not separator or scheme.lower() != "bearer" or not credential:
        raise A2APushVerificationError("push authorization must use Bearer credentials")
    if not hmac.compare_digest(credential, expected_bearer_token):
        raise A2APushVerificationError("push bearer authentication failed")
    if not isinstance(content_type, str) or content_type.split(";", 1)[0].strip().lower() != "application/a2a+json":
        raise A2APushVerificationError("push content type must be application/a2a+json")
    if not isinstance(expected_remote_task_id, str) or not expected_remote_task_id:
        raise ValueError("expected_remote_task_id is required")
    if not isinstance(expected_bari_task_id, str) or not expected_bari_task_id:
        raise ValueError("expected_bari_task_id is required")
    if not 60 <= replay_ttl_seconds <= 2_592_000:
        raise ValueError("replay_ttl_seconds must be between 60 and 2592000 seconds")

    try:
        payload = parse_sse_json_data(raw_body.decode("utf-8", errors="strict"))
        event = parse_stream_response(
            payload,
            bari_task_id=expected_bari_task_id,
            expected_remote_task_id=expected_remote_task_id,
        )
    except (UnicodeDecodeError, A2AStreamError) as exc:
        raise A2APushVerificationError("push payload is not a valid correlated A2A StreamResponse") from exc

    # A2A Message.taskId is optional. Accept a Message notification only
    # when the sender supplies that explicit task binding.
    if event.kind == "message":
        message_task_id = payload["message"].get("taskId")
        if message_task_id != expected_remote_task_id:
            raise A2APushVerificationError("push message cannot be bound to the expected remote task")
        event = replace(event, remote_task_id=message_task_id)
    elif event.remote_task_id != expected_remote_task_id:
        raise A2APushVerificationError("push event cannot be bound to the expected remote task")

    current = int(time.time()) if now is None else now
    if type(current) is not int:
        raise ValueError("now must be an integer timestamp")
    canonical_payload = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    event_id = "push-" + hashlib.sha256(
        expected_remote_task_id.encode("utf-8") + b"." + canonical_payload
    ).hexdigest()
    try:
        claimed = replay_store.claim(event_id, current + replay_ttl_seconds)
    except Exception as exc:
        raise A2APushVerificationError("push replay store is unavailable") from exc
    if claimed is not True:
        raise A2APushVerificationError("push notification was already processed or could not be claimed")
    return VerifiedA2APush(event_id, event)
