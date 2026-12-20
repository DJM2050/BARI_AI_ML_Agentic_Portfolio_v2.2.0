"""Opt-in, local in-memory OpenTelemetry instrumentation.

No exporter is configured by default. This helper deliberately records only
operational metadata and event names, never objectives, prompts, artifact
contents, approval references, or tool arguments.
"""
from __future__ import annotations

from typing import Any


def create_in_memory_tracer(service_name: str = "bari-agentic-control-plane"):
    """Return (tracer, provider, exporter) using an in-memory exporter only."""
    try:
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    except ImportError as exc:
        raise RuntimeError(
            "Tracing requires the optional 'observability' extra: "
            "pip install -e '.[observability]'"
        ) from exc

    exporter = InMemorySpanExporter()
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider.get_tracer("bari_agentic_lab"), provider, exporter


def record_run_summary(tracer: Any, state: Any) -> None:
    """Emit one low-cardinality span summary without sensitive run content."""
    with tracer.start_as_current_span("agent.run.summary") as span:
        span.set_attribute("run.id", state.run_id)
        span.set_attribute("run.status", state.status)
        span.set_attribute("run.event_count", len(state.events))
        span.set_attribute("run.observation_count", len(state.observations))
        span.set_attribute("run.has_approval", bool(state.approval_id))
        for event in state.events:
            event_name = event.get("type")
            if isinstance(event_name, str) and event_name:
                span.add_event(event_name)
