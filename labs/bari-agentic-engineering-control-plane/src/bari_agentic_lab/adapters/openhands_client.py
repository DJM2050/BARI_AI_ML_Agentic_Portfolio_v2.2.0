"""Authenticated, approval-gated OpenHands Agent Server HTTP client.

This adapter uses the Agent Server REST API directly and keeps OpenHands SDK
dependencies out of the BARI control-plane environment. It never retries
mutating requests and never logs credentials or response bodies.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import PurePosixPath
import re
from typing import Any, Protocol
from uuid import UUID

from .approval import ApprovalVerifier, require_bari_approval
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class OpenHandsError(RuntimeError):
    """Base class for sanitized OpenHands transport/API failures."""


class OpenHandsAuthenticationError(OpenHandsError):
    pass


class OpenHandsNotFoundError(OpenHandsError):
    pass


class OpenHandsHTTPError(OpenHandsError):
    def __init__(self, status: int):
        self.status = status
        super().__init__(f"OpenHands Agent Server returned HTTP {status}")


class OpenHandsTransportError(OpenHandsError):
    pass


class OpenHandsStartError(OpenHandsError):
    def __init__(self, conversation_id: str):
        self.conversation_id = conversation_id
        super().__init__(
            f"OpenHands conversation {conversation_id} was created but its run trigger failed; inspect the conversation before retrying"
        )


class Transport(Protocol):
    def __call__(self, request: Request, timeout: float) -> tuple[int, bytes]:
        ...


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _stdlib_transport(request: Request, timeout: float) -> tuple[int, bytes]:
    # Redirects are intentionally not followed: credentials must never be
    # forwarded to a different origin by an automatic redirect handler.
    try:
        with build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
            return response.status, response.read(2_000_001)
    except HTTPError as exc:
        return exc.code, exc.read(2_000_001)
    except (URLError, TimeoutError, OSError) as exc:
        raise OpenHandsTransportError("OpenHands Agent Server request failed") from exc


@dataclass(frozen=True)
class OpenHandsConfig:
    base_url: str
    session_api_key: str
    workspace_root: str
    timeout_seconds: float = 10.0
    max_response_bytes: int = 2_000_000
    max_iterations: int = 12

    def __post_init__(self) -> None:
        parts = urlsplit(self.base_url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("base_url must be an absolute HTTP(S) URL")
        if parts.username or parts.password or parts.query or parts.fragment:
            raise ValueError("base_url must not contain credentials, query or fragment")
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if parts.scheme != "https" and parts.hostname not in local_hosts:
            raise ValueError("non-local OpenHands endpoints require HTTPS")
        if not isinstance(self.session_api_key, str) or len(self.session_api_key.strip()) < 16:
            raise ValueError("a configured session API key of at least 16 characters is required")
        if not isinstance(self.workspace_root, str) or not self.workspace_root.startswith("/"):
            raise ValueError("workspace_root must be an absolute POSIX path on the Agent Server")
        root_parts = PurePosixPath(self.workspace_root).parts
        if any(part in {".", ".."} for part in root_parts):
            raise ValueError("workspace_root must not contain traversal components")
        if not 0.1 <= self.timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 0.1 and 120")
        if not 1_024 <= self.max_response_bytes <= 2_000_000:
            raise ValueError("max_response_bytes must be between 1 KiB and 2 MB")
        if not 1 <= self.max_iterations <= 50:
            raise ValueError("max_iterations must be between 1 and 50")


_TOOL_ALLOWLIST = {"file_editor", "task_tracker"}


class OpenHandsAgentServerClient:
    """Small native REST client for a separately deployed Agent Server.

    The caller must obtain an approval reference from the BARI-side approval
    mechanism before start_conversation. This local reference is not treated
    as an OpenHands identity assertion and is not sent to the remote server.
    """

    def __init__(
        self,
        config: OpenHandsConfig,
        transport: Transport | None = None,
        approval_verifier: ApprovalVerifier | None = None,
    ):
        self.config = config
        self._transport = transport or _stdlib_transport
        self._approval_verifier = approval_verifier
        self._base = config.base_url.rstrip("/")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if not path.startswith("/api/") and path not in {"/health", "/ready", "/server_info"}:
            raise ValueError("unsupported Agent Server route")
        body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "X-Session-API-Key": self.config.session_api_key,
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self._base + path, data=body, headers=headers, method=method)
        try:
            status, raw = self._transport(request, self.config.timeout_seconds)
        except OpenHandsError:
            raise
        except Exception as exc:
            raise OpenHandsTransportError("OpenHands Agent Server transport failed") from exc
        if len(raw) > self.config.max_response_bytes:
            raise OpenHandsTransportError("OpenHands response exceeded configured size limit")
        if status in (401, 403):
            raise OpenHandsAuthenticationError("OpenHands Agent Server rejected authentication or authorization")
        if status == 404:
            raise OpenHandsNotFoundError("OpenHands Agent Server resource was not found")
        if status < 200 or status >= 300:
            raise OpenHandsHTTPError(status)
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OpenHandsTransportError("OpenHands Agent Server returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise OpenHandsTransportError("OpenHands Agent Server returned an unexpected response shape")
        return data

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def readiness(self) -> dict[str, Any]:
        return self._request("GET", "/ready")

    def server_info(self) -> dict[str, Any]:
        return self._request("GET", "/server_info")

    def start_conversation(
        self,
        *,
        task_id: str,
        conversation_id: str,
        objective: str,
        workspace_relative: str,
        agent: dict[str, Any],
        approval_id: str | None,
    ) -> dict[str, Any]:
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a caller-persisted UUID") from exc
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="openhands.start_conversation",
            scope=f"{task_id}:{conversation_id}",
        )
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", task_id):
            raise ValueError("task_id is invalid")
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 4_000:
            raise ValueError("objective must contain 1-4000 characters")
        if not isinstance(workspace_relative, str) or not workspace_relative or workspace_relative.startswith("/"):
            raise ValueError("workspace_relative must be a non-empty relative path")
        parts = workspace_relative.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            raise ValueError("workspace_relative contains an unsafe path component")
        working_dir = self.config.workspace_root.rstrip("/") + "/" + "/".join(parts)
        if not isinstance(agent, dict) or agent.get("kind") != "Agent":
            raise ValueError("agent configuration must declare kind='Agent'")
        llm = agent.get("llm")
        if not isinstance(llm, dict) or not isinstance(llm.get("model"), str) or not llm["model"].strip():
            raise ValueError("agent must include a configured LLM model")
        tools = agent.get("tools")
        if not isinstance(tools, list) or not tools:
            raise ValueError("agent must declare an explicit non-empty tools allowlist")
        normalized_tools: list[dict[str, Any]] = []
        names: list[str] = []
        for tool in tools:
            if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
                raise ValueError("each agent tool must declare a name")
            if set(tool) - {"name", "params"}:
                raise ValueError("agent tool configuration contains unsupported fields")
            params = tool.get("params", {})
            if not isinstance(params, dict) or params:
                raise PermissionError("BARI adapter permits only default, empty tool parameters")
            names.append(tool["name"])
            normalized_tools.append({"name": tool["name"], "params": {}})
        if len(names) != len(set(names)) or not set(names) <= _TOOL_ALLOWLIST:
            raise PermissionError("agent tool configuration exceeds the BARI OpenHands allowlist")
        safe_agent = {"kind": "Agent", "llm": llm, "tools": normalized_tools}
        payload = {
            "conversation_id": conversation_id,
            "agent": safe_agent,
            "workspace": {"kind": "LocalWorkspace", "working_dir": working_dir},
            "initial_message": {
                "role": "user",
                "content": [{"type": "text", "text": objective}],
                "run": False,
            },
            "max_iterations": self.config.max_iterations,
            "tags": {"bari_task_id": task_id},
        }
        result = self._request("POST", "/api/conversations", payload)
        if not isinstance(result.get("id"), str):
            raise OpenHandsTransportError("OpenHands create-conversation response omitted its ID")
        try:
            returned_id = str(UUID(result["id"]))
        except (ValueError, AttributeError) as exc:
            raise OpenHandsTransportError("OpenHands create-conversation response contained an invalid ID") from exc
        if returned_id != conversation_id:
            raise OpenHandsTransportError("OpenHands returned a conversation ID different from the persisted BARI ID")
        # The Agent Server stores the initial message during conversation
        # creation; execution is a distinct POST /run operation. This method
        # triggers it only after the BARI approval verifier authorized this task.
        try:
            self._request("POST", f"/api/conversations/{conversation_id}/run")
        except OpenHandsError as exc:
            raise OpenHandsStartError(conversation_id) from exc
        result["run_started"] = True
        return result

    def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a valid UUID") from exc
        return self._request("GET", f"/api/conversations/{conversation_id}")

    def get_events(self, conversation_id: str) -> dict[str, Any]:
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a valid UUID") from exc
        return self._request("GET", f"/api/conversations/{conversation_id}/events/search?limit=100")

    def get_final_response(self, conversation_id: str) -> dict[str, Any]:
        """Read the final assistant response when the Agent Server has produced one."""
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a valid UUID") from exc
        return self._request("GET", f"/api/conversations/{conversation_id}/agent_final_response")

    def send_message(self, conversation_id: str, message: str, *, approval_id: str | None) -> dict[str, Any]:
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a valid UUID") from exc
        if not isinstance(message, str) or not message.strip() or len(message) > 4_000:
            raise ValueError("message must contain 1-4000 characters")
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="openhands.send_message",
            scope=conversation_id,
        )
        payload = {
            "role": "user",
            "content": [{"type": "text", "text": message}],
            "run": False,
        }
        return self._request("POST", f"/api/conversations/{conversation_id}/events", payload)

    def run_conversation(self, conversation_id: str, *, approval_id: str | None) -> dict[str, Any]:
        """Explicitly trigger an already-prepared conversation after BARI approval."""
        try:
            conversation_id = str(UUID(conversation_id))
        except (ValueError, AttributeError, TypeError) as exc:
            raise ValueError("conversation_id must be a valid UUID") from exc
        require_bari_approval(
            self._approval_verifier,
            approval_id,
            action="openhands.run_conversation",
            scope=conversation_id,
        )
        return self._request("POST", f"/api/conversations/{conversation_id}/run")
