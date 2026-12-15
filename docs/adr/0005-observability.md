# 5. Observability: per-message records, Prometheus, OpenTelemetry to Langfuse

Date: 2026-12-15. Status: accepted.

## Decision
- Every assistant message stores decision, score parts, provider and latency; `GET /stats` aggregates them.
- Prometheus: replies by channel and decision, reply-time histogram.
- OpenTelemetry spans (answer, retrieve, generate). Set `OTEL_EXPORTER_OTLP_ENDPOINT` to send them to Langfuse's OTLP
  endpoint (self-hosted or cloud) or any OTLP backend. Not run in CI.
