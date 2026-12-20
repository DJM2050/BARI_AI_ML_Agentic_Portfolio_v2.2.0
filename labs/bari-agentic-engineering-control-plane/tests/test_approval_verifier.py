import pytest

from bari_agentic_lab.adapters.approval import require_bari_approval


def test_approval_verifier_receives_exact_action_and_resource_scope():
    observed = []
    def verifier(approval_id, action, scope):
        observed.append((approval_id, action, scope))
        return approval_id == "APPROVAL-123" and action == "deploy.change" and scope == "change-001"
    require_bari_approval(verifier, "APPROVAL-123", action="deploy.change", scope="change-001")
    assert observed == [("APPROVAL-123", "deploy.change", "change-001")]


def test_approval_verifier_denies_wrong_scope_and_expired_or_revoked_decisions():
    with pytest.raises(PermissionError, match="absent, expired"):
        require_bari_approval(
            lambda _approval, _action, _scope: False,
            "APPROVAL-123",
            action="deploy.change",
            scope="different-change",
        )


def test_approval_verifier_defaults_to_deny_without_trusted_callback():
    with pytest.raises(PermissionError, match="not configured"):
        require_bari_approval(None, "APPROVAL-123", action="write", scope="task-1")


def test_approval_verifier_exception_fails_closed_without_leaking_detail():
    def broken(_approval, _action, _scope):
        raise RuntimeError("sensitive verifier backend detail")
    with pytest.raises(PermissionError, match="verification failed") as error:
        require_bari_approval(broken, "APPROVAL-123", action="write", scope="task-1")
    assert "sensitive verifier backend detail" not in str(error.value)
