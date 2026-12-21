import pytest

from bari_agentic_lab.adapters.a2a_stream import (
    A2AStreamError,
    iter_sse_data,
    parse_sse_json_data,
    parse_stream_response,
)


def test_sse_parser_yields_data_and_joins_multiline_fields():
    lines = [
        b": heartbeat\r\n",
        b"event: message\r\n",
        b'data: {"task":\r\n',
        b'data: {"id":"remote-1"}}\r\n',
        b"\r\n",
    ]
    assert list(iter_sse_data(lines)) == ['{"task":\n{"id":"remote-1"}}']


def test_sse_parser_handles_bom_and_final_event_without_blank_line():
    assert list(iter_sse_data(["\ufeffdata: {\"message\":{\"messageId\":\"m1\"}}"])) == [
        '{"message":{"messageId":"m1"}}'
    ]


def test_sse_parser_rejects_invalid_utf8_and_non_text_lines():
    with pytest.raises(A2AStreamError, match="UTF-8"):
        list(iter_sse_data([b"data: \xff"]))
    with pytest.raises(A2AStreamError, match="non-text"):
        list(iter_sse_data([object()]))


def test_sse_parser_enforces_total_line_event_and_event_count_limits():
    with pytest.raises(A2AStreamError, match="total size"):
        list(iter_sse_data([b"data: 12345\n"], max_total_bytes=4))
    with pytest.raises(A2AStreamError, match="line"):
        list(iter_sse_data([b"data: " + b"x" * 65_536]))
    with pytest.raises(A2AStreamError, match="event count"):
        list(iter_sse_data(["data: 1\n\n", "data: 2\n\n"], max_events=1))
    with pytest.raises(A2AStreamError, match="event"):
        list(iter_sse_data(["data: " + "x" * 20], max_event_bytes=10))


def test_sse_json_parser_rejects_duplicate_keys_and_nonfinite_numbers():
    with pytest.raises(A2AStreamError, match="strict JSON"):
        parse_sse_json_data('{"task":{},"task":{}}')
    with pytest.raises(A2AStreamError, match="strict JSON"):
        parse_sse_json_data('{"value":NaN}')


def test_parse_stream_response_validates_initial_task_and_state():
    result = parse_stream_response(
        {"task": {"id": "remote-1", "status": {"state": "TASK_STATE_WORKING"},
                  "metadata": {"bari/taskId": "bari-1"}}},
        bari_task_id="bari-1",
    )
    assert result.kind == "task"
    assert result.remote_task_id == "remote-1"
    assert result.bari_status == "running"
    assert result.terminal is False


def test_parse_stream_response_maps_authorization_hold_without_granting_access():
    result = parse_stream_response(
        {"statusUpdate": {"taskId": "remote-1", "status": {"state": "TASK_STATE_AUTH_REQUIRED"}}},
        bari_task_id="bari-1", expected_remote_task_id="remote-1",
    )
    assert result.bari_status == "blocked_pending_approval"
    assert result.requires_local_authorization is True


def test_parse_stream_response_rejects_wrong_task_and_ambiguous_payloads():
    with pytest.raises(A2AStreamError, match="changed"):
        parse_stream_response(
            {"task": {"id": "remote-2", "status": {"state": "TASK_STATE_WORKING"}}},
            bari_task_id="bari-1", expected_remote_task_id="remote-1",
        )
    with pytest.raises(A2AStreamError, match="exactly one"):
        parse_stream_response(
            {"task": {"id": "remote-1", "status": {"state": "TASK_STATE_WORKING"}},
             "message": {"messageId": "m1"}},
            bari_task_id="bari-1",
        )


def test_parse_stream_response_requires_task_binding_for_updates():
    with pytest.raises(A2AStreamError, match="active remote task"):
        parse_stream_response(
            {"artifactUpdate": {"taskId": "remote-2", "artifact": {}}},
            bari_task_id="bari-1", expected_remote_task_id="remote-1",
        )


def test_parse_status_update_final_flag_is_validated_and_respected():
    final_input = parse_stream_response(
        {"statusUpdate": {
            "taskId": "remote-1",
            "status": {"state": "TASK_STATE_INPUT_REQUIRED"},
            "final": True,
        }},
        bari_task_id="bari-1", expected_remote_task_id="remote-1",
    )
    assert final_input.terminal is True
    assert final_input.bari_status == "needs_input"
    with pytest.raises(A2AStreamError, match="final flag"):
        parse_stream_response(
            {"statusUpdate": {
                "taskId": "remote-1",
                "status": {"state": "TASK_STATE_WORKING"},
                "final": "true",
            }},
            bari_task_id="bari-1", expected_remote_task_id="remote-1",
        )
    with pytest.raises(A2AStreamError, match="terminal or interrupted"):
        parse_stream_response(
            {"statusUpdate": {
                "taskId": "remote-1",
                "status": {"state": "TASK_STATE_WORKING"},
                "final": True,
            }},
            bari_task_id="bari-1", expected_remote_task_id="remote-1",
        )
