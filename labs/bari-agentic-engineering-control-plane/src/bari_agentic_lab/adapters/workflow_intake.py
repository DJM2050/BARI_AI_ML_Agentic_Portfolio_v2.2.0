"""Local workflow intake service: validate, derive risk and persist idempotency.

This service does not expose HTTP, dispatch tasks or execute tools. It creates
an auditable acceptance decision for a future authenticated gateway.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .idempotency import IdempotencyResult, SQLiteIdempotencyStore
from .webhook import WebhookTask, parse_webhook_request


@dataclass(frozen=True)
class WorkflowIntakeResult:
    request: WebhookTask
    idempotency: IdempotencyResult


class WorkflowIntakeService:
    def __init__(self, database_path: Path):
        self.store = SQLiteIdempotencyStore(database_path)

    def accept(
        self,
        payload: str | bytes,
        *,
        authenticated_tenant: str,
        authorized_capabilities: set[str] | frozenset[str],
    ) -> WorkflowIntakeResult:
        request = parse_webhook_request(
            payload,
            authenticated_tenant,
            authorized_capabilities=authorized_capabilities,
        )
        response: dict[str, Any] = {
            "schema_version": "1.0",
            "request_id": request.request_id,
            "task_id": request.task.task_id,
            "status": "blocked_pending_approval" if request.approval_required else "accepted_pending_dispatch",
            "approval_required": request.approval_required,
            "risk": request.derived_risk,
        }
        result = self.store.put_once(
            request.idempotency_key,
            request.request_fingerprint,
            response,
        )
        return WorkflowIntakeResult(request, result)
