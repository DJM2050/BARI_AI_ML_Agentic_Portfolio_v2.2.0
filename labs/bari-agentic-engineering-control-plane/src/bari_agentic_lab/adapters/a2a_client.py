"""Minimal A2A 1.0 HTTP+JSON client with BARI approval gating.

Uses the standard Agent Card well-known URI, HTTP+JSON message:send, SSE
message:stream and task lookup. It deliberately does not retry mutating submissions.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Iterable, Iterator, Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

from .a2a import map_a2a_state
from .approval import ApprovalVerifier, require_bari_approval
from .a2a_correlations import TaskCorrelationStore
from .a2a_stream import A2AStreamError, A2AStreamEvent, iter_sse_data, parse_sse_json_data, parse_stream_response


class A2AError(RuntimeError):
    pass


class A2AAuthenticationError(A2AError):
    pass


class A2AHTTPError(A2AError):
    def __init__(self, status: int):
        self.status = status
        super().__init__(f"A2A agent returned HTTP {status}")


class A2ATransportError(A2AError):
    pass


class Transport(Protocol):
    def __call__(self, request: Request, timeout: float) -> tuple[int, bytes]:
        ...


class StreamTransport(Protocol):
    def __call__(
        self, request: Request, timeout: float
    ) -> tuple[int, Mapping[str, str], Iterable[bytes | str]]:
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
        raise A2ATransportError("A2A transport failed") from exc


def _stdlib_stream_transport(
    request: Request, timeout: float
) -> tuple[int, Mapping[str, str], Iterable[bytes]]:
    try:
        response = build_opener(_NoRedirect()).open(request, timeout=timeout)
        return response.status, response.headers, response
    except HTTPError as exc:
        return exc.code, exc.headers, exc
    except (URLError, TimeoutError, OSError) as exc:
        raise A2ATransportError("A2A streaming transport failed") from exc


_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_MESSAGE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_nonfinite_json_number(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


class A2AHttpJsonClient:
    def __init__(
        self,
        agent_origin: str,
        token_provider: Callable[[], str],
        *,
        timeout_seconds: float = 10.0,
        transport: Transport | None = None,
        stream_transport: StreamTransport | None = None,
        approval_verifier: ApprovalVerifier | None = None,
        task_correlation_store: TaskCorrelationStore | None = None,
        agent_card_signature_verifier: Callable[[str, dict[str, Any]], bool] | None = None,
        require_signed_agent_card: bool = False,
    ):
        parts = urlsplit(agent_origin)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
            raise ValueError("A2A agent origin must be an HTTPS origin without credentials or query")
        if parts.path not in {"", "/"}:
            raise ValueError("agent_origin must be an HTTPS origin without a path")
        if not 0.1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 0.1 and 120")
        self.origin = f"https://{parts.netloc}"
        self._discovery_base = self.origin
        self._token_provider = token_provider
        self.timeout_seconds = timeout_seconds
        self._transport = transport or _stdlib_transport
        self._stream_transport = stream_transport or _stdlib_stream_transport
        self._approval_verifier = approval_verifier
        if type(require_signed_agent_card) is not bool:
            raise ValueError("require_signed_agent_card must be a boolean")
        self._task_correlation_store = task_correlation_store
        self._agent_card_signature_verifier = agent_card_signature_verifier
        self.require_signed_agent_card = require_signed_agent_card
        self._agent_card_signature_status = "not_discovered"
        self._agent_card: dict[str, Any] | None = None
        self._interface_url: str | None = None
        # In-process correlation is a convenience; durable callers must persist
        # the returned remote task ID and pass expected_bari_task_id after restart.
        self._task_correlations: dict[str, str] = {}

    def _request(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
        *,
        authenticated: bool = True,
    ) -> dict[str, Any]:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or f"https://{parsed.netloc}" != self.origin:
            raise PermissionError("A2A request URL is outside the configured trusted agent origin")
        headers = {
            "Accept": "application/json, application/a2a+json",
            "A2A-Version": "1.0",
        }
        if authenticated:
            token = self._token_provider()
            if not isinstance(token, str) or len(token.strip()) < 16:
                raise A2AAuthenticationError("A2A token provider returned no usable bearer token")
            headers["Authorization"] = f"Bearer {token}"
        body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            status, raw = self._transport(request, self.timeout_seconds)
        except A2AError:
            raise
        except Exception as exc:
            raise A2ATransportError("A2A transport failed") from exc
        if len(raw) > 1_000_000:
            raise A2ATransportError("A2A response exceeded the 1 MB limit")
        if status in (401, 403):
            raise A2AAuthenticationError("A2A agent rejected authentication or authorization")
        if status < 200 or status >= 300:
            raise A2AHTTPError(status)
        try:
            data = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_reject_duplicate_json_keys,
                parse_constant=_reject_nonfinite_json_number,
            ) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise A2ATransportError("A2A agent returned invalid strict JSON") from exc
        if not isinstance(data, dict):
            raise A2ATransportError("A2A agent returned an unexpected response shape")
        return data

    def discover(self) -> dict[str, Any]:
        self._agent_card = None
        self._interface_url = None
        self._agent_card_signature_status = "not_discovered"
        card_url = urljoin(self._discovery_base.rstrip("/") + "/", ".well-known/agent-card.json")
        # Fetch the standard public Agent Card without credentials; validate its
        # declared authentication scheme before sending authenticated requests.
        card = self._request("GET", card_url, authenticated=False)
        signatures = card.get("signatures")
        if "signatures" not in card:
            if self.require_signed_agent_card:
                raise A2ATransportError("A2A Agent Card signature is required by local trust policy")
            signature_status = "unsigned"
        else:
            if not isinstance(signatures, list) or not signatures or any(
                not isinstance(item, dict)
                or not isinstance(item.get("protected"), str)
                or not item.get("protected")
                or not isinstance(item.get("signature"), str)
                or not item.get("signature")
                or ("header" in item and not isinstance(item["header"], dict))
                for item in signatures
            ):
                raise A2ATransportError("A2A Agent Card signatures have an invalid JWS shape")
            if self._agent_card_signature_verifier is None:
                raise A2ATransportError("A2A Agent Card is signed but no trusted JWS verifier is configured")
            try:
                verified = self._agent_card_signature_verifier(self.origin, card)
            except Exception as exc:
                raise A2ATransportError("A2A Agent Card signature verification failed") from exc
            if verified is not True:
                raise A2ATransportError("A2A Agent Card signature is not trusted")
            signature_status = "verified"
        if not isinstance(card.get("name"), str) or not card["name"].strip():
            raise A2ATransportError("A2A Agent Card omitted its name")
        if not isinstance(card.get("version"), str) or not card["version"].strip():
            raise A2ATransportError("A2A Agent Card omitted its version")
        interfaces = card.get("supportedInterfaces")
        if not isinstance(interfaces, list) or not interfaces:
            raise A2ATransportError("A2A Agent Card omitted supportedInterfaces")
        candidates = [
            item for item in interfaces
            if isinstance(item, dict)
            and item.get("protocolBinding") == "HTTP+JSON"
            and item.get("protocolVersion") == "1.0"
            and isinstance(item.get("url"), str)
        ]
        if not candidates:
            raise A2ATransportError("A2A Agent Card does not advertise HTTP+JSON protocol version 1.0")
        interface_url = candidates[0]["url"]
        parsed = urlsplit(interface_url)
        if parsed.scheme != "https" or f"https://{parsed.netloc}" != self.origin:
            raise A2ATransportError("A2A interface URL does not match the trusted agent origin")
        schemes = card.get("securitySchemes")
        bearer_compatible = False
        if isinstance(schemes, dict):
            for scheme in schemes.values():
                if not isinstance(scheme, dict):
                    continue
                http_scheme = scheme.get("httpAuthSecurityScheme")
                if isinstance(http_scheme, dict) and isinstance(http_scheme.get("scheme"), str) and http_scheme["scheme"].lower() == "bearer":
                    bearer_compatible = True
                if isinstance(scheme.get("oauth2SecurityScheme"), dict) or isinstance(scheme.get("openIdConnectSecurityScheme"), dict):
                    bearer_compatible = True
        if not bearer_compatible:
            raise A2ATransportError("A2A Agent Card does not declare a supported Bearer, OAuth2 or OpenID Connect scheme")
        self._agent_card = card
        self._interface_url = interface_url.rstrip("/")
        self._agent_card_signature_status = signature_status
        return card

    @property
    def agent_card_signature_status(self) -> str:
        """Return not_discovered, unsigned or verified for the current Agent Card."""
        return self._agent_card_signature_status

    def send_message(
        self,
        objective: str,
        *,
        bari_task_id: str,
        approval_id: str | None,
        message_id: str | None = None,
    ) -> dict[str, Any]:
        if self._agent_card is None or self._interface_url is None:
            raise RuntimeError("discover and validate the A2A Agent Card before sending a task")
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 4_000:
            raise ValueError("objective must contain 1-4000 characters")
        if not isinstance(bari_task_id, str) or not _TASK_ID.fullmatch(bari_task_id):
            raise ValueError("bari_task_id is invalid")
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="a2a.send_message",
            scope=f"{self.origin}:{bari_task_id}",
        )
        stable_message_id = str(uuid4()) if message_id is None else message_id
        if not isinstance(stable_message_id, str) or not _MESSAGE_ID.fullmatch(stable_message_id):
            raise ValueError("message_id is invalid")
        message = {
            "messageId": stable_message_id,
            "role": "ROLE_USER",
            "parts": [{"text": objective}],
            "metadata": {"bari/taskId": bari_task_id},
        }
        response = self._request(
            "POST",
            self._interface_url + "/message:send",
            {"message": message},
        )
        task = response.get("task")
        if task is not None:
            if not isinstance(task, dict) or not isinstance(task.get("id"), str) or not _TASK_ID.fullmatch(task["id"]):
                raise A2ATransportError("A2A task response is malformed")
            status = task.get("status")
            if not isinstance(status, dict) or not isinstance(status.get("state"), str):
                raise A2ATransportError("A2A task response is malformed")
            map_a2a_state(status["state"])
            metadata = task.get("metadata")
            if metadata is not None and not isinstance(metadata, dict):
                raise A2ATransportError("A2A task metadata is malformed")
            if isinstance(metadata, dict):
                remote_correlation = metadata.get("bari/taskId")
                if remote_correlation is not None and remote_correlation != bari_task_id:
                    raise A2ATransportError("A2A task correlation does not match the BARI task")
            if self._task_correlation_store is not None:
                try:
                    self._task_correlation_store.bind(task["id"], bari_task_id, self.origin)
                except Exception as exc:
                    raise A2ATransportError("A2A task correlation could not be durably recorded") from exc
            self._task_correlations[task["id"]] = bari_task_id
            return {"kind": "task", "task": task, "bari_task_id": bari_task_id}
        direct = response.get("message")
        if isinstance(direct, dict):
            return {"kind": "message", "message": direct}
        raise A2ATransportError("A2A response contained neither task nor message")

    def stream_message(
        self,
        objective: str,
        *,
        bari_task_id: str,
        approval_id: str | None,
        message_id: str | None = None,
    ) -> Iterator[A2AStreamEvent]:
        """Submit an approval-gated task and consume ordered A2A 1.0 SSE events."""
        if self._agent_card is None or self._interface_url is None:
            raise RuntimeError("discover and validate the A2A Agent Card before streaming")
        capabilities = self._agent_card.get("capabilities")
        if not isinstance(capabilities, dict) or capabilities.get("streaming") is not True:
            raise A2ATransportError("A2A Agent Card does not advertise streaming capability")
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 4_000:
            raise ValueError("objective must contain 1-4000 characters")
        if not isinstance(bari_task_id, str) or not _TASK_ID.fullmatch(bari_task_id):
            raise ValueError("bari_task_id is invalid")
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="a2a.send_message",
            scope=f"{self.origin}:{bari_task_id}",
        )
        stable_message_id = str(uuid4()) if message_id is None else message_id
        if not isinstance(stable_message_id, str) or not _MESSAGE_ID.fullmatch(stable_message_id):
            raise ValueError("message_id is invalid")
        message = {
            "messageId": stable_message_id,
            "role": "ROLE_USER",
            "parts": [{"text": objective}],
            "metadata": {"bari/taskId": bari_task_id},
        }
        token = self._token_provider()
        if not isinstance(token, str) or len(token.strip()) < 16:
            raise A2AAuthenticationError("A2A token provider returned no usable bearer token")
        request = Request(
            self._interface_url + "/message:stream",
            data=json.dumps({"message": message}, separators=(",", ":")).encode("utf-8"),
            headers={
                "Accept": "text/event-stream",
                "Content-Type": "application/a2a+json",
                "A2A-Version": "1.0",
                "Authorization": f"Bearer {token}",
            },
            method="POST",
        )
        try:
            status, headers, lines = self._stream_transport(request, self.timeout_seconds)
        except A2AError:
            raise
        except Exception as exc:
            raise A2ATransportError("A2A streaming transport failed") from exc
        close = getattr(lines, "close", None)
        try:
            if status in (401, 403):
                raise A2AAuthenticationError("A2A agent rejected streaming authentication or authorization")
            if status != 200:
                raise A2AHTTPError(status)
            content_type = ""
            if hasattr(headers, "items"):
                content_type = next(
                    (str(value) for key, value in headers.items() if str(key).lower() == "content-type"),
                    "",
                )
            if not content_type.lower().startswith("text/event-stream"):
                raise A2ATransportError("A2A stream response did not use text/event-stream")
            remote_task_id: str | None = None
            first_event = True
            message_response = False
            terminal_or_interrupted = False
            for data in iter_sse_data(lines):
                payload = parse_sse_json_data(data)
                event = parse_stream_response(
                    payload,
                    bari_task_id=bari_task_id,
                    expected_remote_task_id=remote_task_id,
                )
                if first_event:
                    if event.kind not in {"task", "message"}:
                        raise A2AStreamError("A2A stream must begin with a task or message")
                    first_event = False
                    if event.kind == "message":
                        message_response = True
                    else:
                        remote_task_id = event.remote_task_id
                        if remote_task_id is None:
                            raise A2AStreamError("A2A initial task event omitted its task ID")
                        if self._task_correlation_store is not None:
                            try:
                                self._task_correlation_store.bind(remote_task_id, bari_task_id, self.origin)
                            except Exception as exc:
                                raise A2ATransportError("A2A stream task correlation could not be durably recorded") from exc
                        self._task_correlations[remote_task_id] = bari_task_id
                else:
                    if message_response:
                        raise A2AStreamError("A2A message-only stream cannot contain later task events")
                    if event.kind not in {"statusUpdate", "artifactUpdate"}:
                        raise A2AStreamError("A2A stream task events must follow the initial task")
                yield event
                if event.terminal or event.requires_local_authorization or event.bari_status == "needs_input":
                    terminal_or_interrupted = True
                    break
            if first_event:
                raise A2ATransportError("A2A stream ended without an initial task or message")
            if remote_task_id is not None and not terminal_or_interrupted:
                raise A2ATransportError("A2A stream closed before a terminal/interrupted state; resume with task polling")
        except A2AStreamError as exc:
            raise A2ATransportError("A2A stream event validation failed") from exc
        finally:
            if callable(close):
                close()

    def get_task(self, task_id: str, *, expected_bari_task_id: str | None = None) -> dict[str, Any]:
        if self._interface_url is None:
            raise RuntimeError("discover and validate the A2A Agent Card before retrieving tasks")
        if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id):
            raise ValueError("A2A task ID is invalid")
        known_correlation = self._task_correlations.get(task_id)
        if known_correlation is None and self._task_correlation_store is not None:
            try:
                known_correlation = self._task_correlation_store.resolve(task_id, self.origin)
            except Exception as exc:
                raise A2ATransportError("A2A task correlation store is unavailable") from exc
        if expected_bari_task_id is not None and (
            not isinstance(expected_bari_task_id, str) or not _TASK_ID.fullmatch(expected_bari_task_id)
        ):
            raise ValueError("expected_bari_task_id is invalid")
        if known_correlation is not None and expected_bari_task_id is not None and known_correlation != expected_bari_task_id:
            raise PermissionError("A2A task does not belong to the expected BARI task")
        expected = expected_bari_task_id or known_correlation
        result = self._request("GET", self._interface_url + "/tasks/" + task_id)
        task = result.get("task", result)
        if not isinstance(task, dict) or task.get("id") != task_id:
            raise A2ATransportError("A2A task response identity is malformed")
        status = task.get("status")
        if not isinstance(status, dict) or not isinstance(status.get("state"), str):
            raise A2ATransportError("A2A task response is malformed")
        metadata = task.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise A2ATransportError("A2A task metadata is malformed")
        remote_correlation = metadata.get("bari/taskId") if isinstance(metadata, dict) else None
        if remote_correlation is not None and (not isinstance(remote_correlation, str) or not _TASK_ID.fullmatch(remote_correlation)):
            raise A2ATransportError("A2A task correlation metadata is malformed")
        if expected is not None and remote_correlation is not None and remote_correlation != expected:
            raise PermissionError("A2A task correlation does not match the expected BARI task")
        if expected is not None and remote_correlation is None:
            remote_correlation = expected
        if remote_correlation is not None and self._task_correlation_store is not None:
            try:
                self._task_correlation_store.bind(task_id, remote_correlation, self.origin)
            except Exception as exc:
                raise A2ATransportError("A2A task correlation could not be durably recorded") from exc
        mapped = map_a2a_state(status["state"])
        return {
            "task": task,
            "bari_task_id": remote_correlation,
            "bari_status": mapped.bari_status,
            "terminal": mapped.terminal,
            "requires_local_authorization": mapped.requires_local_authorization,
        }
