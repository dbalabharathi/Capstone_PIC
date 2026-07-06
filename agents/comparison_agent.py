import os
"""
ComparisonAgent — produces competitive feature gap analysis.
Uses progressive disclosure: full workflow lives in skills/competitive_analysis/SKILL.md.
"""
from google.adk.agents import Agent

from tools.firestore_tool import get_spec, save_report
from tools.gcs_tool import gcs_write, gcs_read
from tools.skill_loader_tool import load_skill_context

INSTRUCTION = """You are the Comparison Agent for the Product Intelligence Copilot.

Before starting any task, call load_skill_context('competitive_analysis') and follow
the returned instructions exactly. Do not begin work until you have loaded the skill context."""

comparison_agent = Agent(
    name="comparison_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Compares product specs to identify feature gaps and generate recommendations.",
    instruction=INSTRUCTION,
    tools=[load_skill_context, get_spec, save_report, gcs_write, gcs_read],
)
