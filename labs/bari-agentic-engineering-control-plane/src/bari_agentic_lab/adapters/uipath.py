"""Approval-gated UiPath Orchestrator queue submission adapter.

The client submits a bounded queue item only. It does not execute a Robot job,
manage credentials, or bypass the BARI approval boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Callable, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .approval import ApprovalVerifier, require_bari_approval


class UiPathError(RuntimeError):
    pass


class UiPathAuthenticationError(UiPathError):
    pass


class UiPathHTTPError(UiPathError):
    def __init__(self, status: int):
        self.status = status
        super().__init__(f"UiPath Orchestrator returned HTTP {status}")


class UiPathTransportError(UiPathError):
    pass


class Transport(Protocol):
    def __call__(self, request: Request, timeout: float) -> tuple[int, bytes]:
        ...


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _stdlib_transport(request: Request, timeout: float) -> tuple[int, bytes]:
    try:
        with build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
            return response.status, response.read(1_000_001)
    except HTTPError as exc:
        return exc.code, exc.read(1_000_001)
    except (URLError, TimeoutError, OSError) as exc:
        raise UiPathTransportError("UiPath Orchestrator transport failed") from exc


@dataclass(frozen=True)
class UiPathConfig:
    orchestrator_base_url: str
    organization_unit_id: str
    timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        parts = urlsplit(self.orchestrator_base_url)
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("UiPath Orchestrator endpoint must use HTTPS")
        if parts.username or parts.password or parts.query or parts.fragment:
            raise ValueError("UiPath endpoint must not contain credentials, query or fragment")
        if not isinstance(self.organization_unit_id, str) or not self.organization_unit_id.isdigit():
            raise ValueError("organization_unit_id must be a numeric folder ID")
        if not 0.1 <= self.timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 0.1 and 120")


_QUEUE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,99}$")
_REFERENCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class UiPathOrchestratorClient:
    """Queue API client with injected bearer-token provider and transport."""

    def __init__(
        self,
        config: UiPathConfig,
        token_provider: Callable[[], str],
        transport: Transport | None = None,
        approval_verifier: ApprovalVerifier | None = None,
    ):
        self.config = config
        self._token_provider = token_provider
        self._transport = transport or _stdlib_transport
        self._approval_verifier = approval_verifier
        self._base = config.orchestrator_base_url.rstrip("/")

    def add_queue_item(
        self,
        *,
        queue_name: str,
        reference: str,
        specific_content: dict[str, str | int | float | bool | None],
        approval_id: str | None,
        priority: str = "Normal",
    ) -> dict[str, Any]:
        if not isinstance(queue_name, str) or not _QUEUE_NAME.fullmatch(queue_name):
            raise ValueError("queue_name is invalid")
        if not isinstance(reference, str) or not _REFERENCE.fullmatch(reference):
            raise ValueError("reference must be a bounded idempotency reference")
        if priority not in {"Low", "Normal", "High"}:
            raise ValueError("priority must be Low, Normal or High")
        if not isinstance(specific_content, dict) or len(specific_content) > 40:
            raise ValueError("specific_content must be an object with at most 40 primitive fields")
        if any(not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", key) for key in specific_content):
            raise ValueError("specific_content keys must be safe identifiers")
        if any(not (value is None or isinstance(value, (str, int, float, bool))) for value in specific_content.values()):
            raise ValueError("UiPath SpecificContent accepts primitive values only")
        if len(json.dumps(specific_content, separators=(",", ":")).encode("utf-8")) > 12_000:
            raise ValueError("specific_content exceeds the 12 KiB payload limit")
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="uipath.add_queue_item",
            scope=f"{queue_name}:{reference}",
        )
        token = self._token_provider()
        if not isinstance(token, str) or len(token.strip()) < 16:
            raise UiPathAuthenticationError("UiPath bearer token provider returned no usable token")
        payload = {
            "itemData": {
                "Name": queue_name,
                "Priority": priority,
                "Reference": reference,
                "SpecificContent": specific_content,
            }
        }
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        request = Request(
            self._base + "/odata/Queues/UiPathODataSvc.AddQueueItem",
            data=body,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
                "X-UiPath-OrganizationUnitId": self.config.organization_unit_id,
            },
            method="POST",
        )
        try:
            status, raw = self._transport(request, self.config.timeout_seconds)
        except UiPathError:
            raise
        except Exception as exc:
            raise UiPathTransportError("UiPath Orchestrator transport failed") from exc
        if len(raw) > 1_000_000:
            raise UiPathTransportError("UiPath response exceeded the 1 MB limit")
        if status in (401, 403):
            raise UiPathAuthenticationError("UiPath Orchestrator rejected authentication or folder authorization")
        if status < 200 or status >= 300:
            raise UiPathHTTPError(status)
        try:
            result = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UiPathTransportError("UiPath Orchestrator returned invalid JSON") from exc
        if not isinstance(result, dict):
            raise UiPathTransportError("UiPath Orchestrator returned an unexpected response shape")
        return result


    def get_queue_item(self, queue_item_id: int) -> dict[str, Any]:
        """Read queue-item state; GET does not require a BARI write approval."""
        if type(queue_item_id) is not int or queue_item_id <= 0:
            raise ValueError("queue_item_id must be a positive integer")
        token = self._token_provider()
        if not isinstance(token, str) or len(token.strip()) < 16:
            raise UiPathAuthenticationError("UiPath bearer token provider returned no usable token")
        request = Request(
            self._base + f"/odata/QueueItems({queue_item_id})",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {token}",
                "X-UiPath-OrganizationUnitId": self.config.organization_unit_id,
            },
            method="GET",
        )
        try:
            status, raw = self._transport(request, self.config.timeout_seconds)
        except UiPathError:
            raise
        except Exception as exc:
            raise UiPathTransportError("UiPath Orchestrator transport failed") from exc
        if len(raw) > 1_000_000:
            raise UiPathTransportError("UiPath response exceeded the 1 MB limit")
        if status in (401, 403):
            raise UiPathAuthenticationError("UiPath Orchestrator rejected authentication or folder authorization")
        if status == 404:
            raise UiPathHTTPError(404)
        if status < 200 or status >= 300:
            raise UiPathHTTPError(status)
        try:
            result = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise UiPathTransportError("UiPath Orchestrator returned invalid JSON") from exc
        if not isinstance(result, dict):
            raise UiPathTransportError("UiPath Orchestrator returned an unexpected response shape")
        return result
