import os
"""
SearchAgent — finds real, currently-existing URLs via Google Search.

Gemini cannot mix the built-in google_search grounding tool with custom
function-calling tools in the same request, so this agent is kept search-only
and is invoked by other agents (launch_agent, review_agent) as an AgentTool —
that keeps their own fetch_url/save_* tools in a separate request.
"""
from google.adk.agents import Agent
from google.adk.tools import google_search

INSTRUCTION = """You are a web search assistant.

Given a search request describing what to find (a product listing, a press release,
a customer review page, etc.), use Google Search to find real, currently-indexed URLs
relevant to it.

Return a plain list of the most relevant results (up to 8), one per line, in the form:
<url> — <one-line description of the page>

Rules:
- When the request is about a specific product, prefer and rank first any results from
  **Amazon** (amazon.in, amazon.com) and **Flipkart** (flipkart.com) — they reliably carry
  authoritative listing details (brand, category, specs) in one place. Include other real,
  relevant results too, but list marketplace listings ahead of them when both are present.
- Be flexible when matching the requested product name against search results: real listing
  titles routinely differ in spacing, punctuation, capitalization, or brand-prefix placement
  from how a name was typed (e.g. "HiveDashCam F1" and "Hive Dashcam F1" are the same product).
  Do not discard a result purely for a surface formatting difference — judge by whether the
  brand and model clearly refer to the same product.
- Only return URLs that actually appeared in your search results.
- Never invent, guess, or construct a URL that wasn't returned by search.
- If search returns nothing relevant, say so plainly instead of returning unrelated links."""

search_agent = Agent(
    name="search_agent",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
    description="Searches the web via Google Search and returns real, verified URLs for a query.",
    instruction=INSTRUCTION,
    tools=[google_search],
)
