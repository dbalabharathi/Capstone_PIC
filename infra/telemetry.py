"""
OpenTelemetry setup for PIC trajectory evaluation.

Usage:
  # At app startup (production):
  from infra.telemetry import setup_telemetry
  setup_telemetry()

  # In tests / evaluation harness:
  from infra.telemetry import setup_telemetry, get_exporter
  exporter = setup_telemetry(export_to_memory=True)
  # ... run pipeline ...
  spans = exporter.get_finished_spans()
"""
from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

_provider: TracerProvider | None = None
_memory_exporter: InMemorySpanExporter | None = None


def setup_telemetry(export_to_memory: bool = False) -> InMemorySpanExporter | None:
    """
    Initialise the global OTel TracerProvider.

    Args:
        export_to_memory: Also attach an InMemorySpanExporter so tests and the
                          evaluation harness can inspect finished spans.

    Returns:
        The InMemorySpanExporter when export_to_memory=True, else None.
    """
    global _provider, _memory_exporter

    _provider = TracerProvider()
    mem_exporter: InMemorySpanExporter | None = None

    if export_to_memory:
        mem_exporter = InMemorySpanExporter()
        _memory_exporter = mem_exporter
        # SimpleSpanProcessor is fine for the in-memory exporter (tests only, no I/O).
        _provider.add_span_processor(SimpleSpanProcessor(mem_exporter))

    # Wire to Cloud Trace via OTLP only when an explicit endpoint is configured.
    # Without OTEL_EXPORTER_OTLP_ENDPOINT set, skip entirely so local dev
    # doesn't produce a stream of "connection refused to localhost:4317" warnings.
    import os
    if os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            _provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        except Exception:
            pass

    trace.set_tracer_provider(_provider)
    return mem_exporter


def get_tracer(name: str = "pic") -> trace.Tracer:
    """Return a named tracer from the global provider."""
    return trace.get_tracer(name)


def get_exporter() -> InMemorySpanExporter | None:
    """Return the in-memory exporter (only set when export_to_memory=True)."""
    return _memory_exporter
