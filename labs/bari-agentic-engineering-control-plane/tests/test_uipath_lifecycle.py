import pytest

from bari_agentic_lab.workflows.uipath_lifecycle import assess_uipath_queue_item


class FakeUiPath:
    def __init__(self, item):
        self.item = item
        self.calls = []

    def get_queue_item(self, queue_item_id):
        self.calls.append(queue_item_id)
        return self.item


def item(status="New", **overrides):
    value = {
        "Id": 42,
        "Reference": "document-001",
        "Status": status,
        "Output": {"sensitive": "must-not-be-exposed"},
        "SpecificContent": {"secret": "must-not-be-exposed"},
    }
    value.update(overrides)
    return value


@pytest.mark.parametrize(
    "remote,bari,next_action,terminal",
    [
        ("New", "queued", "monitor", False),
        ("InProgress", "running", "monitor", False),
        ("Successful", "completed", "record_completion", True),
        ("Failed", "failed_pending_review", "human_review", True),
        ("Abandoned", "abandoned_pending_review", "human_review", True),
        ("Retried", "retry_pending_review", "human_review", True),
    ],
)
def test_queue_lifecycle_classifies_status_without_side_effects(remote, bari, next_action, terminal):
    client = FakeUiPath(item(remote))
    result = assess_uipath_queue_item(client, queue_item_id=42, expected_reference="document-001")
    assert client.calls == [42]
    assert result.bari_status == bari
    assert result.next_action == next_action
    assert result.terminal is terminal
    assert result.automatic_retry_allowed is False
    assert result.output_exposed is False
    assert not hasattr(result, "output")


def test_unknown_status_fails_closed_to_human_review():
    result = assess_uipath_queue_item(
        FakeUiPath(item("FutureStatus")),
        queue_item_id=42,
        expected_reference="document-001",
    )
    assert result.bari_status == "blocked_pending_review"
    assert result.next_action == "human_review"
    assert result.automatic_retry_allowed is False


def test_reference_mismatch_blocks_even_when_remote_item_is_successful():
    result = assess_uipath_queue_item(
        FakeUiPath(item("Successful", Reference="another-document")),
        queue_item_id=42,
        expected_reference="document-001",
    )
    assert result.bari_status == "blocked_pending_review"
    assert result.next_action == "verify_remote_identity"
    assert result.terminal is False


def test_remote_id_mismatch_blocks_identity():
    result = assess_uipath_queue_item(
        FakeUiPath(item("Successful", Id=99)),
        queue_item_id=42,
        expected_reference="document-001",
    )
    assert result.bari_status == "blocked_pending_review"
    assert result.next_action == "verify_remote_identity"


def test_invalid_identifiers_rejected_before_remote_read():
    client = FakeUiPath(item())
    with pytest.raises(ValueError):
        assess_uipath_queue_item(client, queue_item_id=0, expected_reference="document-001")
    with pytest.raises(ValueError):
        assess_uipath_queue_item(client, queue_item_id=42, expected_reference="")
    assert client.calls == []
