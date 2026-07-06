import os
"""
LaunchAgent — discovers newly launched products.
Uses progressive disclosure: full workflow lives in skills/launch_discovery/SKILL.md.
"""
from google.adk.agents import Agent

from tools.fetch_tool import fetch_url
from tools.firestore_tool import save_product, list_products
from tools.gcs_tool import gcs_write
from tools.remote_search_tool import search_agent_tool
from tools.skill_loader_tool import load_skill_context

INSTRUCTION = """You are the Launch Agent for the Product Intelligence Copilot.

Before starting any task, call load_skill_context('launch_discovery') and follow
the returned instructions exactly. Do not begin work until you have loaded the skill context."""

launch_agent = Agent(
    name="launch_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Discovers newly launched products for a category/brand within a time window.",
    instruction=INSTRUCTION,
    tools=[
        load_skill_context,
        search_agent_tool,
        fetch_url,
        save_product,
        list_products,
        gcs_write,
    ],
)
