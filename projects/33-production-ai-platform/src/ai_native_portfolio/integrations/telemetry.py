from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator


@dataclass(frozen=True)
class TelemetryConfig:
    service_name: str
    otlp_endpoint: str
    environment: str = "development"


def configure_opentelemetry(config: TelemetryConfig):
    """Configure OTLP tracing; imports heavy dependencies lazily."""
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install the 'observability' optional dependencies to enable OpenTelemetry") from exc

    resource = Resource.create({"service.name": config.service_name, "deployment.environment": config.environment})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=config.otlp_endpoint.rstrip("/") + "/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return trace.get_tracer(config.service_name)


class NoopTracer:
    @contextmanager
    def start_as_current_span(self, name: str) -> Iterator["NoopSpan"]:
        yield NoopSpan(name)


class NoopSpan:
    def __init__(self, name: str) -> None:
        self.name = name
        self.attributes: dict[str, Any] = {}

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def record_exception(self, exc: BaseException) -> None:
        self.attributes["exception.type"] = type(exc).__name__
