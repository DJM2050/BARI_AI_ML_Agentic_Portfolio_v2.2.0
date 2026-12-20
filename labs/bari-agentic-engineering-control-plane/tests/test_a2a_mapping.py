import pytest

from bari_agentic_lab.adapters.a2a import map_a2a_state


@pytest.mark.parametrize(
    "remote,local,terminal,approval",
    [
        ("TASK_STATE_SUBMITTED", "submitted", False, False),
        ("TASK_STATE_WORKING", "running", False, False),
        ("TASK_STATE_COMPLETED", "completed", True, False),
        ("TASK_STATE_FAILED", "failed", True, False),
        ("TASK_STATE_CANCELED", "cancelled", True, False),
        ("TASK_STATE_REJECTED", "rejected", True, False),
        ("TASK_STATE_INPUT_REQUIRED", "needs_input", False, False),
        ("TASK_STATE_AUTH_REQUIRED", "blocked_pending_approval", False, True),
    ],
)
def test_a2a_state_mapping(remote, local, terminal, approval):
    result = map_a2a_state(remote)
    assert result.bari_status == local
    assert result.terminal is terminal
    assert result.requires_local_authorization is approval


def test_unknown_a2a_state_is_rejected():
    with pytest.raises(ValueError):
        map_a2a_state("TASK_STATE_RUNNING")
