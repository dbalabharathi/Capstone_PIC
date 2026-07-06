"""
A2A server entrypoint — exposes search_agent as a standalone network service instead
of running it in-process. This is the one agent in the pipeline that's genuinely
stateless and network-shaped (no Firestore/GCS side effects), so it's the honest
candidate for a real Agent2Agent deployment.

Run locally with:
  uvicorn agents.search_service:app --host 0.0.0.0 --port 8001

launch_agent and review_agent reach this over HTTP via tools.remote_search_tool
(RemoteA2aAgent), pointed at SEARCH_SERVICE_URL.

The A2A agent card this process serves advertises an RPC URL (host/port/protocol)
that a remote caller uses for every subsequent request — it must be the address the
*caller* can actually reach, not just where this process happens to bind. Locally
that's localhost:8001. On Cloud Run, uvicorn always binds 0.0.0.0:$PORT, but the
public address is the assigned https://*.run.app hostname, which isn't known until
after the first deploy — set SEARCH_SERVICE_PUBLIC_URL to that hostname once you
have it (see deploy/cloudbuild-search.yaml).
"""
import os
from urllib.parse import urlparse

# This process is a separate entrypoint from main.py, so it needs its own .env load —
# without GOOGLE_GENAI_USE_VERTEXAI/GOOGLE_CLOUD_PROJECT set, the model falls back to
# the API-key-only Gemini Developer API path and fails with "No API key was provided."
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from google.adk.a2a.utils.agent_to_a2a import to_a2a

from agents.search_agent import search_agent

_public_url = os.environ.get("SEARCH_SERVICE_PUBLIC_URL")
if _public_url:
    _parsed = urlparse(_public_url)
    _host = _parsed.hostname
    _protocol = _parsed.scheme
    _port = _parsed.port or (443 if _protocol == "https" else 80)
else:
    _host = os.environ.get("SEARCH_SERVICE_HOST", "localhost")
    _protocol = "http"
    _port = int(os.environ.get("SEARCH_SERVICE_PORT", "8001"))

app = to_a2a(search_agent, host=_host, port=_port, protocol=_protocol)
