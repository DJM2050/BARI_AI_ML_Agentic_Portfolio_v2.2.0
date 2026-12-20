"""A2A 1.0 task-state translation; remote authorization is never trusted as BARI approval."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class A2ATaskState(str, Enum):
    SUBMITTED = "TASK_STATE_SUBMITTED"
    WORKING = "TASK_STATE_WORKING"
    COMPLETED = "TASK_STATE_COMPLETED"
    FAILED = "TASK_STATE_FAILED"
    CANCELED = "TASK_STATE_CANCELED"
    REJECTED = "TASK_STATE_REJECTED"
    INPUT_REQUIRED = "TASK_STATE_INPUT_REQUIRED"
    AUTH_REQUIRED = "TASK_STATE_AUTH_REQUIRED"


@dataclass(frozen=True)
class BARIStateMapping:
    bari_status: str
    terminal: bool
    requires_local_authorization: bool = False


_MAPPING = {
    A2ATaskState.SUBMITTED: BARIStateMapping("submitted", False),
    A2ATaskState.WORKING: BARIStateMapping("running", False),
    A2ATaskState.COMPLETED: BARIStateMapping("completed", True),
    A2ATaskState.FAILED: BARIStateMapping("failed", True),
    A2ATaskState.CANCELED: BARIStateMapping("cancelled", True),
    A2ATaskState.REJECTED: BARIStateMapping("rejected", True),
    A2ATaskState.INPUT_REQUIRED: BARIStateMapping("needs_input", False),
    A2ATaskState.AUTH_REQUIRED: BARIStateMapping("blocked_pending_approval", False, True),
}


def map_a2a_state(raw_state: str) -> BARIStateMapping:
    """Map a protocol state; AUTH_REQUIRED only creates a BARI approval hold."""
    try:
        state = A2ATaskState(raw_state)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"unsupported A2A 1.0 task state: {raw_state!r}") from exc
    return _MAPPING[state]
