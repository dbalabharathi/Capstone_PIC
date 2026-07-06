"""
Product Intelligence Copilot — FastAPI entry point.

Runs the CoordinatorAgent via the ADK Runner.

Local dev (also run agents.search_service separately — see README):
  uvicorn main:app --reload --port 8000

Endpoints:
  POST /run     — run the pipeline; body: { "message": "..." }
  GET  /health  — liveness check
  GET  /docs    — Swagger UI
"""
import json
import os
import re
import uuid

# Load .env before anything else so all SDK clients pick up the variables.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv optional; export vars manually if not installed

import traceback

import vertexai
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.cloud import storage as gcs_storage
from google.genai import types
from pydantic import BaseModel

from agents.coordinator import coordinator
from infra.telemetry import setup_telemetry

# ── Startup ────────────────────────────────────────────────────────────────────

setup_telemetry()

vertexai.init(
    project=os.environ.get("GCP_PROJECT_ID"),
    location=os.environ.get("GCP_REGION", "us-central1"),
)

_session_service = InMemorySessionService()
_runner = Runner(
    agent=coordinator,
    app_name="pic",
    session_service=_session_service,
    auto_create_session=True,
)

# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(title="Product Intelligence Copilot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / response models ──────────────────────────────────────────────────

class RunRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    session_id: str = ""


class RunResponse(BaseModel):
    session_id: str
    events: list[dict]
    final_response: str
    verification: dict | None = None


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


def _parse_final_response(text: str) -> dict | None:
    """Best-effort parse of the coordinator's final text as JSON (may be ```-fenced)."""
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return None


def _unverified_report_locations(report_locations: list[str]) -> list[str]:
    """
    Cross-check each claimed gs:// report path actually exists in GCS.

    The coordinator's own text summary is not trustworthy on its own: it has been
    observed in production reporting pipeline_status="completed" with a nonzero
    reports_generated count and a plausible-looking gs:// path for a report that
    was never actually persisted (report_agent generated the text but never called
    save_report/gcs_write). Returns the subset of claimed paths that don't exist.
    """
    unverified = []
    client = gcs_storage.Client(project=os.environ.get("GCP_PROJECT_ID"))
    for uri in report_locations:
        match = re.match(r"^gs://([^/]+)/(.+)$", uri)
        if not match:
            unverified.append(uri)
            continue
        bucket_name, blob_path = match.groups()
        try:
            if not client.bucket(bucket_name).blob(blob_path).exists():
                unverified.append(uri)
        except Exception:
            unverified.append(uri)
    return unverified


@app.post("/run")
async def run_pipeline(req: RunRequest):
    """Run the full PIC multi-agent pipeline."""
    session_id = req.session_id or str(uuid.uuid4())

    new_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=req.message)],
    )

    collected_events: list[dict] = []
    final_text = ""

    try:
        async for event in _runner.run_async(
            user_id=req.user_id,
            session_id=session_id,
            new_message=new_message,
        ):
            event_dict = {"author": event.author, "type": str(type(event).__name__)}
            if event.content and event.content.parts:
                texts = [p.text for p in event.content.parts if hasattr(p, "text") and p.text]
                if texts:
                    event_dict["text"] = "\n".join(texts)
                    final_text = event_dict["text"]
                # Tool calls/results carry no text — without these, a run that stops
                # partway through is a black box (which agent tool ran, in what order,
                # did the last one even get called). Surface them so the UI's raw
                # "Agent response" view can answer that without re-running with a
                # one-off debug script.
                calls = [
                    {"name": p.function_call.name, "args": p.function_call.args}
                    for p in event.content.parts
                    if getattr(p, "function_call", None)
                ]
                if calls:
                    event_dict["tool_calls"] = calls
                responses = [
                    {
                        "name": p.function_response.name,
                        "result": str(p.function_response.response)[:500],
                    }
                    for p in event.content.parts
                    if getattr(p, "function_response", None)
                ]
                if responses:
                    event_dict["tool_responses"] = responses
            collected_events.append(event_dict)
    except Exception as exc:
        tb = traceback.format_exc()
        raise HTTPException(status_code=500, detail={"error": str(exc), "traceback": tb})

    verification = None
    parsed = _parse_final_response(final_text)
    if parsed and parsed.get("pipeline_status") == "completed":
        claimed = parsed.get("report_locations") or []
        products_analysed = parsed.get("products_analysed") or 0
        if products_analysed and not claimed:
            verification = {"verified": False, "reason": "products_analysed > 0 but no report_locations were claimed"}
        elif products_analysed and len(claimed) < products_analysed:
            # The coordinator's own instructions already say not to claim completion until
            # every analysed product has a report — but that's prompt advice, not a guarantee.
            # Observed in production: 2 products discovered and speced/reviewed, but the
            # coordinator stopped calling report_agent after the first and still returned
            # pipeline_status="completed" with reports_generated=1. Catch the count mismatch
            # mechanically rather than trusting the self-report.
            verification = {
                "verified": False,
                "reason": (
                    f"only {len(claimed)} report(s) claimed for {products_analysed} "
                    f"analysed product(s) — pipeline stopped before covering all of them"
                ),
            }
        else:
            unverified = _unverified_report_locations(claimed)
            verification = (
                {"verified": False, "reason": f"claimed report(s) not found in GCS: {unverified}"}
                if unverified
                else {"verified": True}
            )

    return {
        "session_id": session_id,
        "events": collected_events,
        "final_response": final_text,
        "verification": verification,
    }
