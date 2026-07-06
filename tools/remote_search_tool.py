"""
A2A client — reaches the standalone search_agent service (agents/search_service.py)
over the network instead of running search_agent in-process.

Wrapped as an AgentTool so launch_agent and review_agent can call it exactly like
they would any other agent tool; the network hop is invisible to their instructions.
"""
import os

from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from google.adk.tools.agent_tool import AgentTool

SEARCH_SERVICE_URL = os.environ.get("SEARCH_SERVICE_URL", "http://localhost:8001")

remote_search_agent = RemoteA2aAgent(
    name="search_agent",
    description="Searches the web via Google Search and returns real, verified URLs for a query.",
    agent_card=f"{SEARCH_SERVICE_URL}/.well-known/agent.json",
)

search_agent_tool = AgentTool(agent=remote_search_agent)
