"""Strict parser and policy mapper for the proposed n8n webhook contract.

This module does not expose an HTTP endpoint or authenticate callers. The
hosting gateway must provide the verified tenant identity.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re

from .contracts import AgentTask


_REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
_TENANT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_CAPABILITY_RISK = {
    "read_workspace": "read",
    "propose_changes": "write",
    "run_tests": "high",
}


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


@dataclass(frozen=True)
class WebhookTask:
    request_id: str
    tenant_id: str
    task: AgentTask
    derived_risk: str
    approval_required: bool
    idempotency_key: str
    request_fingerprint: str


def parse_webhook_request(
    payload: str | bytes,
    authenticated_tenant: str,
    *,
    authorized_capabilities: set[str] | frozenset[str],
) -> WebhookTask:
    """Validate a bounded webhook body and derive risk server-side.

    The caller must pass a tenant identity obtained from verified gateway
    credentials; a tenant field in the JSON body is never accepted.
    """
    if not isinstance(authenticated_tenant, str) or not _TENANT_ID.fullmatch(authenticated_tenant):
        raise ValueError("authenticated tenant identity is missing or invalid")
    if not isinstance(authorized_capabilities, (set, frozenset)) or not authorized_capabilities <= set(_CAPABILITY_RISK):
        raise ValueError("server-side authorized capabilities are missing or invalid")
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    if not isinstance(raw, bytes) or len(raw) > 16_384:
        raise ValueError("webhook body must be bytes/text and no larger than 16 KiB")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("webhook body must be valid strict UTF-8 JSON without duplicate keys") from exc
    expected = {"schema_version", "request_id", "task_id", "objective", "constraints", "requested_capabilities"}
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError("webhook payload has missing or unsupported fields")
    if data["schema_version"] != "1.0":
        raise ValueError("unsupported webhook schema_version")
    request_id = data["request_id"]
    if not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id):
        raise ValueError("request_id is invalid")
    constraints = data["constraints"]
    capabilities = data["requested_capabilities"]
    if not isinstance(constraints, list) or not all(isinstance(x, str) for x in constraints):
        raise ValueError("constraints must be a list of strings")
    if not isinstance(capabilities, list) or not capabilities or not all(isinstance(x, str) for x in capabilities):
        raise ValueError("requested_capabilities must be a non-empty list of strings")
    if len(set(capabilities)) != len(capabilities) or not set(capabilities) <= set(_CAPABILITY_RISK):
        raise ValueError("requested capabilities contain duplicates or unsupported values")
    if not set(capabilities) <= authorized_capabilities:
        raise PermissionError("requested capabilities exceed authenticated caller authorization")
    risk_order = {"read": 0, "write": 1, "high": 2}
    derived_risk = max((_CAPABILITY_RISK[c] for c in capabilities), key=lambda risk: risk_order[risk])
    task = AgentTask(
        task_id=data["task_id"],
        objective=data["objective"],
        constraints=tuple(constraints),
        allowed_capabilities=tuple(capabilities),
    )
    from .contracts import validate_task
    validate_task(task)
    key_material = f"{authenticated_tenant}\0{request_id}".encode("utf-8")
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return WebhookTask(
        request_id=request_id,
        tenant_id=authenticated_tenant,
        task=task,
        derived_risk=derived_risk,
        approval_required=derived_risk in {"write", "high"},
        idempotency_key=hashlib.sha256(key_material).hexdigest(),
        request_fingerprint=fingerprint,
    )
