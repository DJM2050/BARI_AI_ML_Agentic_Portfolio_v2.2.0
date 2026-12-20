"""Authenticated WSGI intake gateway for n8n and enterprise workflow events.

The deployment injects a trusted principal resolver. This module never trusts
tenant identity, capabilities or risk labels from the request body.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Callable
from wsgiref.types import WSGIEnvironment

from .idempotency import IdempotencyConflict
from .workflow_intake import WorkflowIntakeService


@dataclass(frozen=True)
class GatewayPrincipal:
    tenant_id: str
    capabilities: frozenset[str]


PrincipalResolver = Callable[[str], GatewayPrincipal | None]


class WorkflowIntakeWSGI:
    def __init__(self, intake_service: WorkflowIntakeService, principal_resolver: PrincipalResolver):
        if not callable(principal_resolver):
            raise ValueError("a trusted principal_resolver is required")
        self.intake_service = intake_service
        self.principal_resolver = principal_resolver

    @staticmethod
    def _respond(start_response, status: str, payload: dict):
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        start_response(status, [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
        ])
        return [body]

    def __call__(self, environ: WSGIEnvironment, start_response):
        if environ.get("REQUEST_METHOD") != "POST" or environ.get("PATH_INFO") != "/v1/workflows/intake":
            return self._respond(start_response, "404 Not Found", {"error": "not_found"})
        if environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._respond(start_response, "415 Unsupported Media Type", {"error": "application_json_required"})
        try:
            content_length = int(environ.get("CONTENT_LENGTH") or "0")
        except (TypeError, ValueError):
            return self._respond(start_response, "400 Bad Request", {"error": "invalid_content_length"})
        if content_length <= 0:
            return self._respond(start_response, "400 Bad Request", {"error": "empty_request_body"})
        if content_length > 16_384:
            return self._respond(start_response, "413 Payload Too Large", {"error": "request_too_large"})
        authorization = environ.get("HTTP_AUTHORIZATION", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip() or " " in token.strip():
            return self._respond(start_response, "401 Unauthorized", {"error": "bearer_authentication_required"})
        try:
            principal = self.principal_resolver(token.strip())
        except Exception:
            principal = None
        if not isinstance(principal, GatewayPrincipal):
            return self._respond(start_response, "401 Unauthorized", {"error": "invalid_or_expired_credentials"})
        try:
            body = environ["wsgi.input"].read(content_length)
            if len(body) != content_length:
                return self._respond(start_response, "400 Bad Request", {"error": "incomplete_request_body"})
            result = self.intake_service.accept(
                body,
                authenticated_tenant=principal.tenant_id,
                authorized_capabilities=principal.capabilities,
            )
        except IdempotencyConflict:
            return self._respond(start_response, "409 Conflict", {"error": "idempotency_conflict"})
        except PermissionError:
            return self._respond(start_response, "403 Forbidden", {"error": "capability_not_authorized"})
        except ValueError:
            return self._respond(start_response, "400 Bad Request", {"error": "invalid_workflow_request"})
        except Exception:
            return self._respond(start_response, "500 Internal Server Error", {"error": "workflow_intake_failed"})
        payload = dict(result.idempotency.response)
        payload["idempotency_disposition"] = result.idempotency.disposition
        code = "200 OK" if result.idempotency.disposition == "replay" else "202 Accepted"
        return self._respond(start_response, code, payload)


def create_wsgi_app(
    intake_service: WorkflowIntakeService,
    principal_resolver: PrincipalResolver,
) -> WorkflowIntakeWSGI:
    """Create the WSGI application with an externally managed token resolver."""
    return WorkflowIntakeWSGI(intake_service, principal_resolver)
