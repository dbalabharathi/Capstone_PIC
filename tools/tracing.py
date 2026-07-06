"""
Tracing decorator for ADK tools.
Wraps each tool call with an OpenTelemetry span named "tool.<function_name>".
Span attributes capture arguments (truncated) and outcome for trajectory evaluation.
"""
from __future__ import annotations

import functools
from contextvars import ContextVar
from typing import Callable

from opentelemetry import trace
from opentelemetry.trace import StatusCode

_MAX_ATTR_LEN = 512

# Tracks which agent is currently executing so tool spans carry the correct "agent" attribute.
# Set via set_agent_context() before dispatching to a sub-agent.
_current_agent: ContextVar[str] = ContextVar("current_agent", default="pipeline")


def set_agent_context(agent_name: str) -> None:
    """
    Declare the active agent so that all subsequent @traced_tool spans in this
    context carry agent=<agent_name>.  Call this before delegating work to each
    sub-agent so that spans_to_traces() can group spans by agent correctly.

    Example (in an ADK before-agent hook or coordinator logic):
        set_agent_context("spec_agent")
    """
    _current_agent.set(agent_name)


def traced_tool(fn: Callable) -> Callable:
    """
    Decorator that wraps an ADK tool function with an OTel span.

    The span is named "tool.<fn.__name__>" and carries:
      - agent           : active agent name from set_agent_context()
      - arg.<n>         : positional argument values (truncated to 512 chars)
      - kwarg.<name>    : keyword argument values (truncated)
      - result.length   : character length of the return value
      - error           : exception message on failure

    Tool functions that return an "ERROR: ..." string (rather than raising) are
    recorded with StatusCode.ERROR so that telemetry accurately reflects failures.

    functools.wraps preserves the original signature and docstring so ADK's
    tool schema introspection continues to work correctly.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        tracer = trace.get_tracer("pic.tools")
        with tracer.start_as_current_span(f"tool.{fn.__name__}") as span:
            span.set_attribute("agent", _current_agent.get())
            for i, arg in enumerate(args):
                span.set_attribute(f"arg.{i}", str(arg)[:_MAX_ATTR_LEN])
            for k, v in kwargs.items():
                span.set_attribute(f"kwarg.{k}", str(v)[:_MAX_ATTR_LEN])
            try:
                result = fn(*args, **kwargs)
                result_str = str(result)
                span.set_attribute("result.length", len(result_str))
                # Tools signal errors via "ERROR: ..." return strings instead of raising.
                # Propagate that signal into the span so telemetry reflects the failure.
                if isinstance(result, str) and result.startswith("ERROR:"):
                    span.set_status(StatusCode.ERROR, result_str[:_MAX_ATTR_LEN])
                else:
                    span.set_status(StatusCode.OK)
                return result
            except Exception as exc:
                span.record_exception(exc)
                span.set_status(StatusCode.ERROR, str(exc))
                raise

    return wrapper
