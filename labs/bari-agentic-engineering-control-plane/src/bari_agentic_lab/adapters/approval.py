"""Shared fail-closed approval verification contract for external adapters."""
from __future__ import annotations

from typing import Protocol
import re


_APPROVAL_REFERENCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")


class ApprovalVerifier(Protocol):
    def __call__(self, approval_id: str, action: str, scope: str) -> bool:
        """Verify an active, unexpired BARI approval for the exact action/scope."""
        ...


def require_bari_approval(
    verifier: ApprovalVerifier | None,
    approval_id: str | None,
    *,
    action: str,
    scope: str,
) -> None:
    """Deny by default unless a trusted BARI verifier approves this action."""
    if not isinstance(approval_id, str) or not _APPROVAL_REFERENCE.fullmatch(approval_id):
        raise PermissionError("a valid BARI approval reference is required")
    if verifier is None:
        raise PermissionError("BARI approval verifier is not configured; external action denied")
    try:
        approved = verifier(approval_id, action, scope)
    except Exception as exc:
        raise PermissionError("BARI approval verification failed; external action denied") from exc
    if approved is not True:
        raise PermissionError("BARI approval is absent, expired or not scoped to this action")
