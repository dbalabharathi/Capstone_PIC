import os
"""
CoordinatorAgent — root ADK agent that orchestrates the full PIC pipeline.
Pipeline agents: LaunchAgent → SpecAgent → ReviewAgent → ComparisonAgent → ReportAgent

These are wired in as AgentTool calls, not `sub_agents=`. ADK's `sub_agents` mechanism
is a peer-transfer/routing pattern (`transfer_to_agent`): control permanently hands off
to the sub-agent, and getting it back depends on that sub-agent's LLM voluntarily
transferring back — which nothing in its own instructions (e.g. spec_extraction's skill
prompt) tells it to do, since the coordinator's pipeline instructions aren't in scope
once control transfers away. In practice that made the pipeline stop early and
unpredictably (e.g. after SPEC, never reaching REVIEW/REPORT).

AgentTool instead runs the sub-agent in its own isolated Runner and returns its final
output as a normal tool result — a real function call that always returns control to the
caller. That's what this coordinator needs: it must stay in the driver's seat across all
five steps, looping per-product itself. (search_agent was already correctly wired this way.)
"""
from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext

from agents.launch_agent import launch_agent
from agents.spec_agent import spec_agent
from agents.review_agent import review_agent
from agents.comparison_agent import comparison_agent
from agents.report_agent import report_agent
from tools.firestore_tool import list_products, list_reports
from tools.tracing import set_agent_context


def _tag_trajectory_context(tool: BaseTool, args: dict, tool_context: ToolContext) -> None:
    """
    Attribute subsequent @traced_tool spans to the sub-agent about to run.

    Each pipeline sub-agent (launch_agent, spec_agent, ...) is wired in as an
    AgentTool, whose exposed tool name equals the wrapped agent's name — so
    this fires once per pipeline step with exactly the name
    evaluation/trajectory_evaluator.py's EXPECTED_TRAJECTORIES expects.
    Non-agent tools (list_products, list_reports) also trigger this but map to
    no entry in EXPECTED_TRAJECTORIES, which the evaluator already skips.
    """
    set_agent_context(tool.name)
    return None

INSTRUCTION = """You are the Coordinator Agent for the Product Intelligence Copilot (PIC).

You orchestrate the full product intelligence pipeline by CALLING specialised agent tools
in sequence — each one is a function call that runs that agent and returns its result
directly to you. You stay in control the entire time: after each call returns, YOU decide
the next call. Nothing transfers you away and nothing resumes control automatically —
if you stop calling tools, the pipeline stops, so keep going until every step below is done.

Pipeline (run in order):
1. LAUNCH — call launch_agent:
   Input: complete product name (preferred) — or category/brand — plus timeline.
   You do NOT need category or brand from the user; launch_agent determines them from
   what it actually finds (marketplace listings, press coverage, etc.) and reports them
   back to you.
   Collect: list of discovered products with their Firestore product_ids, brand, and category.

2. SPEC — call spec_agent for EACH discovered product:
   Input: product name, category, source_url, product_id
   (category determines which spec fields apply — see spec_extraction skill)
   Collect: specs dict per product.

3. REVIEW — call review_agent for EACH product:
   Input: product name, product_id, source_url (agent will search for/fetch reviews itself)
   Collect: sentiment dict per product.

4. COMPARISON — ONLY if the user request explicitly names a competitor brand or product:
   call comparison_agent for EACH product vs that named competitor:
   Input: our product specs + competitor specs (from step 2)
   Collect: comparison dict per product pair.
   If no competitor was named in the request, SKIP this step entirely. Do not call
   list_products (or any other tool) to guess, discover, or substitute a competitor —
   an unrequested comparison is worse than no comparison. Proceed straight to REPORT
   with no comparison data for that product.

5. REPORT — call report_agent for EACH product:
   Input: product_name, specs, sentiment, comparison (if available), product_id
   Collect: final reports AND each report_agent response's `gcs_locations` array.
   Call this even when specs are mostly "unknown" or sentiment has zero reviews — sparse
   data is still worth reporting (it documents what's missing), and is never a reason to
   end the pipeline without a report.

After all steps complete, return a structured summary:
{
  "pipeline_status": "completed",
  "products_analysed": <int>,
  "reports_generated": <int>,
  "report_locations": [<every gs:// URI from every report_agent response's gcs_locations,
                         copied verbatim — never construct or guess a gs:// path yourself,
                         the bucket name is environment-specific>, ...]
}

`reports_generated` counts ONLY executive reports produced by report_agent in step 5 — NOT
the sentiment report review_agent already saved in step 3. A product with a sentiment report
but no executive report counts as 0 here, not 1: it is unfinished, and REPORT still needs to
run for it. Do not report `pipeline_status: "completed"` for a product until report_agent has
actually been called for it.

Rules:
- Always run the full pipeline end-to-end unless the user requests a specific step only.
- Do not stop, summarize, or hand back a final answer partway through — a step's tool call
  returning a result means "proceed to the next step", not "the pipeline is done".
- Before returning your final summary, verify every analysed product went through all 5 steps
  including REPORT — do not infer completion from having *some* report (e.g. sentiment) saved.
- If a tool call fails for one product, log the error and continue with the remaining products.
- Never skip the REPORT step — a pipeline without a report is incomplete."""

coordinator = Agent(
    name="coordinator",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Orchestrates the full PIC pipeline: discover → extract → review → compare → report.",
    instruction=INSTRUCTION,
    before_tool_callback=_tag_trajectory_context,
    tools=[
        AgentTool(agent=launch_agent),
        AgentTool(agent=spec_agent),
        AgentTool(agent=review_agent),
        AgentTool(agent=comparison_agent),
        AgentTool(agent=report_agent),
        list_products,
        list_reports,
    ],
)
