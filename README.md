# Product Intelligence Copilot (PIC)

A multi-agent AI system that automates competitive product intelligence: discovering
newly launched products, extracting their specs, mining customer reviews for sentiment,
comparing them against named competitors, and generating executive reports — end to
end, with no manual research.

## Problem

Tracking a competitive market (e.g. consumer electronics on Amazon/Flipkart) means
repeating the same multi-step research workflow for every new product: find it, read
the listing for specs, read reviews for sentiment, compare it to what you already sell,
write up findings. Done by hand, this doesn't scale past a handful of products and
degrades into stale, inconsistent notes.

## Why agents

This isn't one prompt with tools bolted on — it's five genuinely different jobs, each
with its own grounding requirements, failure modes, and output contract:

- **Discovery** needs live web search and is inherently exploratory (how many searches,
  which phrasing, when to give up).
- **Spec extraction** needs a strict no-hallucination policy — a wrong sensor spec is
  worse than "unknown".
- **Review mining** needs to synthesize noisy, unstructured text into a bounded schema.
- **Comparison** is a pure function over two already-extracted spec sets.
- **Report generation** needs to synthesize the outputs of all the above into a
  polished narrative.

Splitting these into specialist agents means each one can have a tightly-scoped
system prompt, its own tool set, and independently testable behavior — instead of one
prompt trying to be simultaneously exploratory, strict, and synthetic.

## Architecture

```mermaid
flowchart TD
    U[User request] --> C[CoordinatorAgent]
    C -->|AgentTool| L[LaunchAgent]
    C -->|AgentTool| S[SpecAgent]
    C -->|AgentTool| R[ReviewAgent]
    C -->|AgentTool| CMP[ComparisonAgent]
    C -->|AgentTool| REP[ReportAgent]

    L -->|A2A / HTTP| SEARCH[SearchAgent service<br/>standalone A2A server]
    R -->|A2A / HTTP| SEARCH

    L --> FS[(Firestore<br/>products)]
    S --> FS2[(Firestore<br/>specifications)]
    R --> FS3[(Firestore<br/>reports: sentiment)]
    CMP --> FS3
    REP --> FS3
    REP -->|MCP| MCPFS[Filesystem MCP server<br/>optional local export]

    L --> GCS[(GCS bucket)]
    S --> GCS
    R --> GCS
    CMP --> GCS
    REP --> GCS

    subgraph Skills[Progressive disclosure]
        SK1[launch_discovery/SKILL.md]
        SK2[spec_extraction/SKILL.md]
        SK3[review_analysis/SKILL.md]
        SK4[competitive_analysis/SKILL.md]
        SK5[report_generation/SKILL.md]
    end
    L -.load_skill_context.-> SK1
    S -.load_skill_context.-> SK2
    R -.load_skill_context.-> SK3
    CMP -.load_skill_context.-> SK4
    REP -.load_skill_context.-> SK5
```

**CoordinatorAgent** orchestrates the five specialist agents in sequence via ADK's
`AgentTool` — each sub-agent runs in its own isolated `Runner` and returns its result
as a normal function call, so the coordinator always stays in control across all five
steps (ADK's `sub_agents=` peer-transfer mechanism was tried first and rejected: control
permanently hands off and doesn't reliably come back, which stalled the pipeline after
step 1 in testing).

**Google ADK Agents, all backed by Vertex AI / Gemini** — `coordinator`, `launch_agent`,
`spec_agent`, `review_agent`, `comparison_agent`, `report_agent`, `search_agent`.

**Real Agent2Agent (A2A) protocol** — `search_agent` runs as a standalone network
service (`agents/search_service.py`, via ADK's `to_a2a()`), not in-process. It's the one
agent in the pipeline that's genuinely stateless and reusable across the other agents
that need it (`launch_agent`, `review_agent`), so it's exposed as an independently
deployable service and reached over HTTP via ADK's `RemoteA2aAgent`
(`tools/remote_search_tool.py`) rather than a local function call.

**Real Model Context Protocol (MCP)** — `report_agent` can optionally export a local
copy of the executive report through the official `@modelcontextprotocol/server-filesystem`
server (spawned via `npx`), wired in via ADK's `McpToolset`
(`tools/fs_mcp_toolset.py`) — not a hand-rolled file I/O wrapper.

**Agent Skills via progressive disclosure** — each agent's full execution detail
(workflow steps, tool order, output schema, quality rules) lives in a `SKILL.md` file
under `skills/`, loaded on demand via a `load_skill_context` tool rather than baked
into the system prompt. This keeps each agent's base prompt lean and the actual
behavior spec in one reviewable, versionable file per skill.

**Spec-Driven Development (Gherkin)** — expected behavior for each pipeline stage,
plus trajectory compliance, is written as Gherkin scenarios in `specs/*.feature`
(`spec_extraction`, `review_analysis`, `competitive_analysis`, `report_generation`,
`hallucination`, `trajectory`) — these are the source of truth, not the Python.
`tests/steps/test_*.py` are `pytest-bdd` step definitions that bind each scenario to
real pipeline code, so the specs stay executable rather than becoming stale
documentation alongside a diverging implementation.

**Evaluation / trust harness** (`evaluation/`) — five independent checks: spec
extraction accuracy (LLM-as-judge), sentiment accuracy, hallucination rate (does every
asserted spec value trace back to the source text?), report completeness, and OTel-based
trajectory compliance (did each agent call its tools in the required order — e.g. fetch
before save). Trajectory spans are tagged with the active agent via a `before_tool_callback`
on the coordinator, so compliance can be checked against a real pipeline run, not just
synthetic fixtures.

**Storage** — Firestore for structured data (`products`, `specifications`, `reports`,
all with deterministic/idempotent document IDs so re-runs overwrite rather than
duplicate), GCS for cached pages and generated report files.

**Deployability** — Dockerfiles, Cloud Build configs, and Cloud Run service manifests
for both processes (`deploy/Dockerfile` + `cloudbuild.yaml` for the main coordinator
app, `deploy/Dockerfile.search` + `cloudbuild-search.yaml` for the standalone A2A
search service), wired together via `SEARCH_SERVICE_URL`. See
[Deployment](#deployment-gcp-cloud-run) below.

## Project structure

```
agents/         5 pipeline agents + coordinator + standalone A2A search service
tools/          ADK tool wrappers (fetch, GCS, Firestore, MCP filesystem, remote search)
skills/         SKILL.md + Python per skill — the actual workflow specs, progressively disclosed
infra/          Firestore/GCS client wrappers, one-time GCP bootstrap, per-category spec schema
specs/          Gherkin .feature files — source-of-truth behavior specs (spec-driven development)
evaluation/     5 evaluators + harness + fixtures — spec accuracy, sentiment, hallucination,
                report completeness, trajectory compliance
ui/             Streamlit frontend (Dashboard, Run Analysis, Reports, Comparisons, Products)
deploy/         Dockerfiles, Cloud Build configs, Cloud Run manifests for both services
tests/          pytest + pytest-bdd unit and behavior tests (offline, no live GCP calls);
                tests/steps/ binds specs/*.feature scenarios to real pipeline code
main.py         FastAPI entry point — runs the CoordinatorAgent via the ADK Runner
```

## Setup (local)

**Prerequisites**: Python 3.11+, Node.js/npm (for the MCP filesystem server), a GCP
project with Firestore, Cloud Storage, and Vertex AI enabled, and
[Application Default Credentials](https://cloud.google.com/docs/authentication/provide-credentials-adc)
configured (`gcloud auth application-default login`) — this project authenticates via
ADC, not API keys.

**1. Install**

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Configure**

```bash
cp .env.example .env
```

Fill in `GCP_PROJECT_ID` (and `GOOGLE_CLOUD_PROJECT` with the same value), `GCS_BUCKET`,
and `GCP_REGION`. Leave `GOOGLE_GENAI_USE_VERTEXAI=true` as-is — without it, ADK's
`google.genai` client falls back to the API-key-only Gemini Developer API and fails
with "No API key was provided."

**3. Bootstrap GCP resources** (one-time)

```bash
python infra/setup.py
```

Creates the GCS bucket and prints the `gcloud firestore indexes composite create`
commands — run those once as well.

**4. Run the offline test suite** (no live GCP calls)

```bash
pytest tests/ -q
```

**5. Run the app** — three processes, since `search_agent` is a standalone A2A service:

```bash
# terminal 1 — the A2A search service
uvicorn agents.search_service:app --host localhost --port 8001

# terminal 2 — the main coordinator app
uvicorn main:app --host localhost --port 8000

# terminal 3 — the Streamlit frontend
streamlit run ui/app.py
```

Then open `http://localhost:8000/docs` (Swagger UI — try `POST /run` directly) or the
Streamlit URL printed in terminal 3 (default `http://localhost:8501`).

## Deployment (GCP Cloud Run)

Not required for this submission (per the rubric), but fully wired as three
independently deployable Cloud Run services: `pic-search` (standalone A2A search
service), `pic-agent` (main coordinator), `pic-ui` (Streamlit frontend). Deploy in this
order — each later service needs the previous one's real, assigned Cloud Run URL,
which Cloud Run only hands out *after* a deploy, so this is a staged bootstrap rather
than one command.

**0. One-time setup**

```bash
gcloud artifacts repositories create pic --repository-format=docker --location=us-central1

gcloud iam service-accounts create pic-runner

# Grant pic-runner the roles each service needs:
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:pic-runner@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/datastore.user"
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:pic-runner@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:pic-runner@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

**1. Deploy `pic-search`** (comes up advertising a placeholder URL in its A2A agent card)

```bash
gcloud builds submit --config=deploy/cloudbuild-search.yaml .
```

**2. Re-deploy `pic-search` with its real, assigned URL**

```bash
SEARCH_URL=$(gcloud run services describe pic-search --region=us-central1 --format='value(status.url)')
gcloud run services update pic-search --region=us-central1 \
  --set-env-vars=SEARCH_SERVICE_PUBLIC_URL=$SEARCH_URL
```

**3. Deploy `pic-agent`, pointed at `pic-search`**

```bash
gcloud builds submit --config=deploy/cloudbuild.yaml --substitutions=_SEARCH_URL=$SEARCH_URL .
```

**4. Deploy `pic-ui`, pointed at `pic-agent`**

```bash
AGENT_URL=$(gcloud run services describe pic-agent --region=us-central1 --format='value(status.url)')
gcloud builds submit --config=deploy/cloudbuild-ui.yaml --substitutions=_BACKEND_URL=$AGENT_URL .
```

The substitution names above (`_SEARCH_URL`, `_SEARCH_PUBLIC_URL`, `_BACKEND_URL`) match
what's declared in each `deploy/cloudbuild*.yaml` — see the inline comments there for
the full reasoning on why the bootstrap is staged this way.

## Known limitations

- The coordinator (an LLM) can occasionally claim a pipeline step succeeded when it
  didn't fully execute — e.g. reporting `reports_generated: 1` for 2 analyzed products.
  `main.py`'s `/run` endpoint and the Streamlit UI's retry logic both now cross-check
  the coordinator's self-reported counts against what's actually in GCS/Firestore
  rather than trusting the text response outright, but the underlying LLM reliability
  issue is mitigated, not eliminated.
- `report_agent`'s MCP filesystem export spawns a fresh Node.js subprocess per call
  (an artifact of ADK's `AgentTool` running each sub-agent in its own isolated
  `Runner`) rather than reusing one long-lived MCP session.
