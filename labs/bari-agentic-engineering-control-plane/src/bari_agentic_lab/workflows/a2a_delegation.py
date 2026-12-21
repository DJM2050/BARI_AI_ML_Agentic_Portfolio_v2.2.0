"""WF-13: A2A specialist-agent delegation preflight.

This pack evaluates data-sharing and capability scope before the A2A client is
called. It does not discover peers, transmit task content or authorize delegation.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Callable
from urllib.parse import urlsplit

from bari_agentic_lab.adapters.a2a import map_a2a_state
from bari_agentic_lab.adapters.a2a_stream import A2AStreamEvent


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ALLOWED_CAPABILITIES = {"read_workspace", "propose_changes", "run_tests"}
_DATA_CLASSIFICATIONS = {"public", "internal", "confidential", "restricted"}


@dataclass(frozen=True)
class A2ADelegationRequest:
    request_id: str
    task_id: str
    agent_origin: str
    objective: str
    data_classification: str
    includes_personal_data: bool
    requested_capabilities: tuple[str, ...]
    evidence_requirements: tuple[str, ...]
    max_remote_iterations: int = 8


@dataclass(frozen=True)
class A2ADelegationAssessment:
    request_id: str
    task_id: str
    agent_origin: str
    status: str
    risk: str
    findings: tuple[str, ...]
    requires_bari_approval: bool
    data_owner_review_required: bool
    human_review_required: bool
    delegation_authorized: bool = False


def assess_a2a_delegation(request: A2ADelegationRequest) -> A2ADelegationAssessment:
    """Check data classification, peer origin and remote capability scope."""
    for name in ("request_id", "task_id"):
        value = getattr(request, name)
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ValueError(f"{name} is invalid")
    parts = urlsplit(request.agent_origin) if isinstance(request.agent_origin, str) else None
    if parts is None or parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("agent_origin must be an HTTPS origin without credentials")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("agent_origin must not contain a path, query or fragment")
    if not isinstance(request.objective, str) or not 1 <= len(request.objective.strip()) <= 2000:
        raise ValueError("objective must contain 1-2000 characters")
    if not isinstance(request.data_classification, str) or request.data_classification not in _DATA_CLASSIFICATIONS:
        raise ValueError("data_classification is unsupported")
    if type(request.includes_personal_data) is not bool:
        raise ValueError("includes_personal_data must be a boolean")
    if not isinstance(request.requested_capabilities, tuple) or not request.requested_capabilities or not all(isinstance(x, str) for x in request.requested_capabilities):
        raise ValueError("requested_capabilities must be a non-empty tuple of strings")
    if len(set(request.requested_capabilities)) != len(request.requested_capabilities):
        raise ValueError("requested_capabilities contains duplicates")
    if not set(request.requested_capabilities) <= _ALLOWED_CAPABILITIES:
        raise ValueError("requested_capabilities exceeds the A2A delegation allowlist")
    if not isinstance(request.evidence_requirements, tuple) or not request.evidence_requirements or len(request.evidence_requirements) > 20:
        raise ValueError("evidence_requirements must contain 1-20 entries")
    if any(not isinstance(x, str) or not x.strip() or len(x) > 256 for x in request.evidence_requirements):
        raise ValueError("evidence_requirements must contain bounded non-empty strings")
    if len(set(request.evidence_requirements)) != len(request.evidence_requirements):
        raise ValueError("evidence_requirements contains duplicates")
    if type(request.max_remote_iterations) is not int or not 1 <= request.max_remote_iterations <= 20:
        raise ValueError("max_remote_iterations must be between 1 and 20")

    findings: list[str] = []
    if request.data_classification in {"confidential", "restricted"}:
        findings.append("data_classification_not_permitted_for_remote_delegation")
    if request.includes_personal_data:
        findings.append("personal_data_requires_local_processing")
    if not findings and request.data_classification == "internal":
        findings.append("data_owner_review_required")

    risk = "write" if set(request.requested_capabilities) & {"propose_changes", "run_tests"} else "read"
    status = "blocked_data_policy" if any(
        item in findings for item in (
            "data_classification_not_permitted_for_remote_delegation",
            "personal_data_requires_local_processing",
        )
    ) else "eligible_for_approval_review"

    return A2ADelegationAssessment(
        request_id=request.request_id,
        task_id=request.task_id,
        agent_origin=f"{parts.scheme}://{parts.netloc}",
        status=status,
        risk=risk,
        findings=tuple(findings),
        requires_bari_approval=True,
        data_owner_review_required=request.data_classification == "internal",
        human_review_required=True,
        delegation_authorized=False,
    )


@dataclass(frozen=True)
class A2ADelegationExecution:
    assessment: A2ADelegationAssessment
    remote_task_id: str
    remote_state: str
    bari_task_id: str
    bari_status: str
    terminal: bool


DataPolicyVerifier = Callable[[str, str, str, str, bool], bool]
DataOwnerReviewVerifier = Callable[[str, str, str], bool]


def _verify_delegation_policy(
    client: Any,
    request: A2ADelegationRequest,
    *,
    data_policy_verifier: DataPolicyVerifier | None,
    data_owner_review_verifier: DataOwnerReviewVerifier | None,
) -> A2ADelegationAssessment:
    assessment = assess_a2a_delegation(request)
    if assessment.status != "eligible_for_approval_review":
        raise PermissionError("A2A delegation is blocked by the data-sharing policy")
    if getattr(client, "origin", None) != assessment.agent_origin:
        raise PermissionError("A2A client origin does not match the assessed peer origin")
    if data_policy_verifier is None:
        raise PermissionError("trusted data-policy verification is required before remote delegation")
    try:
        data_policy_ok = data_policy_verifier(
            request.request_id, request.task_id, assessment.agent_origin,
            request.data_classification, request.includes_personal_data,
        )
    except Exception as exc:
        raise PermissionError("data-policy verification failed; delegation denied") from exc
    if data_policy_ok is not True:
        raise PermissionError("data-policy verification is absent or denied")
    if assessment.data_owner_review_required:
        if data_owner_review_verifier is None:
            raise PermissionError("internal data requires verified data-owner review")
        try:
            approved = data_owner_review_verifier(
                request.request_id, request.task_id, assessment.agent_origin
            )
        except Exception as exc:
            raise PermissionError("data-owner review verification failed; delegation denied") from exc
        if approved is not True:
            raise PermissionError("data-owner review is absent or not scoped to this delegation")
    return assessment


def execute_approved_a2a_delegation(
    client: Any,
    request: A2ADelegationRequest,
    *,
    approval_id: str,
    data_policy_verifier: DataPolicyVerifier | None = None,
    data_owner_review_verifier: DataOwnerReviewVerifier | None = None,
) -> A2ADelegationExecution:
    """Run data-policy preflight, then invoke the BARI-approval-gated A2A client."""
    assessment = _verify_delegation_policy(
        client, request,
        data_policy_verifier=data_policy_verifier,
        data_owner_review_verifier=data_owner_review_verifier,
    )
    send = getattr(client, "send_message", None)
    if not callable(send):
        raise ValueError("client must expose send_message")
    result = send(
        request.objective,
        bari_task_id=request.task_id,
        approval_id=approval_id,
    )
    if not isinstance(result, dict) or result.get("bari_task_id") != request.task_id:
        raise RuntimeError("A2A client response did not preserve the BARI task correlation")
    task = result.get("task")
    if result.get("kind") != "task" or not isinstance(task, dict):
        raise RuntimeError("A2A client response is not a task delegation result")
    remote_task_id = task.get("id")
    if not isinstance(remote_task_id, str) or not _ID.fullmatch(remote_task_id):
        raise RuntimeError("A2A client response omitted a valid remote task identity")
    status = task.get("status")
    if not isinstance(status, dict) or not isinstance(status.get("state"), str):
        raise RuntimeError("A2A client response omitted the remote task state")
    try:
        mapped = map_a2a_state(status["state"])
    except ValueError as exc:
        raise RuntimeError("A2A client response contained an unsupported task state") from exc
    return A2ADelegationExecution(
        assessment=assessment,
        remote_task_id=remote_task_id,
        remote_state=status["state"],
        bari_task_id=request.task_id,
        bari_status=mapped.bari_status,
        terminal=mapped.terminal,
    )


def stream_approved_a2a_delegation(
    client: Any,
    request: A2ADelegationRequest,
    *,
    approval_id: str,
    data_policy_verifier: DataPolicyVerifier | None = None,
    data_owner_review_verifier: DataOwnerReviewVerifier | None = None,
) -> Iterator[A2AStreamEvent]:
    """Run WF-13 policy gates, then consume the A2A client's separately approved SSE stream."""
    _verify_delegation_policy(
        client, request,
        data_policy_verifier=data_policy_verifier,
        data_owner_review_verifier=data_owner_review_verifier,
    )
    stream = getattr(client, "stream_message", None)
    if not callable(stream):
        raise ValueError("client must expose stream_message")
    yield from stream(
        request.objective,
        bari_task_id=request.task_id,
        approval_id=approval_id,
    )
