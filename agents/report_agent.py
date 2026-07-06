import os
"""
ReportAgent — synthesizes all outputs into an executive report.
Uses progressive disclosure: full workflow lives in skills/report_generation/SKILL.md.
"""
from google.adk.agents import Agent

from tools.firestore_tool import save_report, list_reports
from tools.fs_mcp_toolset import filesystem_mcp_toolset
from tools.gcs_tool import gcs_write, gcs_read
from tools.skill_loader_tool import load_skill_context

INSTRUCTION = """You are the Report Agent for the Product Intelligence Copilot.

Before starting any task, call load_skill_context('report_generation') and follow
the returned instructions exactly. Do not begin work until you have loaded the skill context."""

report_agent = Agent(
    name="report_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Generates Markdown + JSON executive reports from product intelligence data.",
    instruction=INSTRUCTION,
    tools=[load_skill_context, save_report, list_reports, gcs_write, gcs_read, filesystem_mcp_toolset],
)
