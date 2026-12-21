"""Strict parser and validator for A2A 1.0 HTTP+JSON Server-Sent Events."""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Iterable, Iterator

from .a2a import map_a2a_state

_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_EVENT_KEYS = ("task", "message", "statusUpdate", "artifactUpdate")


class A2AStreamError(ValueError):
    """Malformed or unsafe A2A streaming response."""


@dataclass(frozen=True)
class A2AStreamEvent:
    kind: str
    remote_task_id: str | None
    bari_task_id: str
    bari_status: str | None
    terminal: bool
    requires_local_authorization: bool
    payload: dict[str, Any]


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_nonfinite(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def iter_sse_data(
    lines: Iterable[bytes | str],
    *,
    max_total_bytes: int = 5_000_000,
    max_event_bytes: int = 1_000_000,
    max_events: int = 10_000,
) -> Iterator[str]:
    """Yield SSE data payloads from line-oriented or chunk-oriented transports."""
    total = 0
    count = 0
    data_lines: list[str] = []
    event_size = 0
    first_line = True
    for raw_chunk in lines:
        if isinstance(raw_chunk, bytes):
            try:
                chunk = raw_chunk.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise A2AStreamError("SSE stream contains invalid UTF-8") from exc
            chunk_size = len(raw_chunk)
        elif isinstance(raw_chunk, str):
            chunk = raw_chunk
            chunk_size = len(raw_chunk.encode("utf-8"))
        else:
            raise A2AStreamError("SSE transport yielded a non-text chunk")
        total += chunk_size
        if total > max_total_bytes:
            raise A2AStreamError("SSE stream exceeded the total size limit")
        for raw_line in chunk.splitlines(keepends=True):
            line_size = len(raw_line.encode("utf-8"))
            if line_size > 65_536:
                raise A2AStreamError("SSE line exceeded the 64 KiB limit")
            line = raw_line
            if first_line:
                line = line.removeprefix("\ufeff")
                first_line = False
            line = line.rstrip("\r\n")
            if line == "":
                if data_lines:
                    count += 1
                    if count > max_events:
                        raise A2AStreamError("SSE stream exceeded the event count limit")
                    yield "\n".join(data_lines)
                data_lines = []
                event_size = 0
                continue
            if line.startswith(":"):
                continue
            field, separator, value = line.partition(":")
            if not separator:
                value = ""
            elif value.startswith(" "):
                value = value[1:]
            if field == "data":
                event_size += len(value.encode("utf-8"))
                if event_size > max_event_bytes:
                    raise A2AStreamError("SSE event exceeded the 1 MB limit")
                data_lines.append(value)
    if data_lines:
        count += 1
        if count > max_events:
            raise A2AStreamError("SSE stream exceeded the event count limit")
        yield "\n".join(data_lines)


def parse_stream_response(
    payload: Any,
    *,
    bari_task_id: str,
    expected_remote_task_id: str | None = None,
) -> A2AStreamEvent:
    """Validate one A2A StreamResponse and normalize its task state."""
    if not isinstance(payload, dict):
        raise A2AStreamError("A2A stream data must be a JSON object")
    present = [key for key in _EVENT_KEYS if key in payload]
    if len(present) != 1:
        raise A2AStreamError("A2A StreamResponse must contain exactly one event payload")
    kind = present[0]
    value = payload[kind]
    if not isinstance(value, dict):
        raise A2AStreamError("A2A stream event payload must be an object")

    if kind == "task":
        remote_id = value.get("id")
        status = value.get("status")
        if not isinstance(remote_id, str) or not _TASK_ID.fullmatch(remote_id):
            raise A2AStreamError("A2A stream task omitted a valid task ID")
        if expected_remote_task_id is not None and remote_id != expected_remote_task_id:
            raise A2AStreamError("A2A stream task ID changed during the stream")
        if not isinstance(status, dict) or not isinstance(status.get("state"), str):
            raise A2AStreamError("A2A stream task omitted a valid status")
        metadata = value.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise A2AStreamError("A2A stream task metadata is malformed")
        if isinstance(metadata, dict) and "bari/taskId" in metadata and metadata["bari/taskId"] != bari_task_id:
            raise A2AStreamError("A2A stream task BARI correlation mismatch")
        try:
            mapped = map_a2a_state(status["state"])
        except ValueError as exc:
            raise A2AStreamError("A2A stream task contains an unsupported task state") from exc
        return A2AStreamEvent(
            kind, remote_id, bari_task_id, mapped.bari_status,
            mapped.terminal, mapped.requires_local_authorization, value,
        )

    if kind == "message":
        message_id = value.get("messageId")
        if not isinstance(message_id, str) or not message_id:
            raise A2AStreamError("A2A stream message omitted messageId")
        return A2AStreamEvent(kind, None, bari_task_id, None, True, False, value)

    remote_id = value.get("taskId")
    if not isinstance(remote_id, str) or not _TASK_ID.fullmatch(remote_id):
        raise A2AStreamError(f"A2A {kind} event omitted a valid taskId")
    if expected_remote_task_id is None or remote_id != expected_remote_task_id:
        raise A2AStreamError(f"A2A {kind} event does not match the active remote task")
    if kind == "statusUpdate":
        status = value.get("status")
        if not isinstance(status, dict) or not isinstance(status.get("state"), str):
            raise A2AStreamError("A2A statusUpdate omitted a valid task status")
        try:
            mapped = map_a2a_state(status["state"])
        except ValueError as exc:
            raise A2AStreamError("A2A statusUpdate contains an unsupported task state") from exc
        final = value.get("final", False)
        if type(final) is not bool:
            raise A2AStreamError("A2A statusUpdate final flag must be a boolean")
        interrupted = mapped.requires_local_authorization or mapped.bari_status == "needs_input"
        if final and not mapped.terminal and not interrupted:
            raise A2AStreamError("A2A final statusUpdate must be terminal or interrupted")
        return A2AStreamEvent(
            kind, remote_id, bari_task_id, mapped.bari_status,
            mapped.terminal or final, mapped.requires_local_authorization, value,
        )
    artifact = value.get("artifact")
    if not isinstance(artifact, dict):
        raise A2AStreamError("A2A artifactUpdate omitted an artifact object")
    return A2AStreamEvent(kind, remote_id, bari_task_id, None, False, False, value)


def parse_sse_json_data(data: str) -> dict[str, Any]:
    """Parse one SSE data field using strict JSON object-key and number rules."""
    try:
        value = json.loads(
            data,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonfinite,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise A2AStreamError("A2A SSE data is not valid strict JSON") from exc
    if not isinstance(value, dict):
        raise A2AStreamError("A2A SSE data must decode to a JSON object")
    return value
