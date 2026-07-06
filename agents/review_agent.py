import os
"""
ReviewAgent — mines customer reviews for sentiment and themes.
Uses progressive disclosure: full workflow lives in skills/review_analysis/SKILL.md.
"""
from google.adk.agents import Agent

from tools.fetch_tool import fetch_url
from tools.firestore_tool import save_report
from tools.gcs_tool import gcs_write
from tools.remote_search_tool import search_agent_tool
from tools.skill_loader_tool import load_skill_context

INSTRUCTION = """You are the Review Agent for the Product Intelligence Copilot.

Before starting any task, call load_skill_context('review_analysis') and follow
the returned instructions exactly. Do not begin work until you have loaded the skill context."""

review_agent = Agent(
    name="review_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Mines customer reviews for sentiment score, themes, and top complaints.",
    instruction=INSTRUCTION,
    tools=[
        load_skill_context,
        search_agent_tool,
        fetch_url,
        save_report,
        gcs_write,
    ],
)
