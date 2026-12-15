"""OpenTelemetry spans. Set OTEL_EXPORTER_OTLP_ENDPOINT (for Langfuse: https://<host>/api/public/otel with basic-auth headers)
to export; without it spans are created and dropped."""
import os
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_provider = TracerProvider(resource=Resource.create({"service.name": "support-rag"}))
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    _provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(_provider)
_tracer = trace.get_tracer("support-rag")


@contextmanager
def span(name: str, **attrs):
    with _tracer.start_as_current_span(name) as s:
        for k, v in attrs.items():
            s.set_attribute(k, v)
        yield s
