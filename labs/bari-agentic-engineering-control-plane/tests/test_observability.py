from pathlib import Path

import pytest

from bari_agentic_lab.durable import DurableAgentControlPlane
from bari_agentic_lab.observability import create_in_memory_tracer, record_run_summary


def test_in_memory_trace_contains_operational_summary_not_sensitive_content(tmp_path: Path):
    tracer, provider, exporter = create_in_memory_tracer()
    state = DurableAgentControlPlane(tmp_path).run(
        "SENSITIVE_OBJECTIVE_SHOULD_NOT_BE_EXPORTED", "trace-001"
    )
    record_run_summary(tracer, state)
    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    span = spans[0]
    assert span.name == "agent.run.summary"
    assert span.attributes["run.id"] == "trace-001"
    assert span.attributes["run.status"] == "blocked_pending_approval"
    assert span.attributes["run.has_approval"] is False
    assert "SENSITIVE_OBJECTIVE_SHOULD_NOT_BE_EXPORTED" not in str(span.attributes)
    assert all("SENSITIVE" not in str(event.attributes) for event in span.events)
    provider.shutdown()


def test_observability_module_has_no_exporter_side_effect_by_default():
    # Creating the tracer explicitly chooses an in-memory exporter. The helper
    # never configures OTLP, HTTP, gRPC, or a vendor backend.
    tracer, provider, exporter = create_in_memory_tracer()
    assert exporter.get_finished_spans() == []
    provider.shutdown()
