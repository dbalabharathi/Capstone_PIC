import os
"""
SpecAgent — extracts structured product specifications.
Uses progressive disclosure: full workflow lives in skills/spec_extraction/SKILL.md.
"""
from google.adk.agents import Agent

from tools.fetch_tool import fetch_url
from tools.firestore_tool import save_spec, get_spec
from tools.gcs_tool import gcs_write, gcs_read
from tools.skill_loader_tool import load_skill_context

INSTRUCTION = """You are the Spec Agent for the Product Intelligence Copilot.

Before starting any task, call load_skill_context('spec_extraction') and follow
the returned instructions exactly. Do not begin work until you have loaded the skill context."""

spec_agent = Agent(
    name="spec_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Extracts structured specifications from product pages — no hallucination.",
    instruction=INSTRUCTION,
    tools=[load_skill_context, fetch_url, save_spec, get_spec, gcs_write, gcs_read],
)
