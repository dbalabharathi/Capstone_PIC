"""
Real MCP integration — connects to the official filesystem MCP server (spawned via
npx) instead of the retired hand-rolled FilesystemMCP wrapper. Scoped to the local
data/ directory so agents can optionally read/write local files through the actual
Model Context Protocol rather than a bespoke Python class.

Known cost: report_agent is invoked via AgentTool, which runs each call in its own
isolated Runner (see agents/coordinator.py) — ADK creates a fresh McpToolset session
per Runner rather than sharing one across calls, so a new `npx` subprocess is spawned
on every report_agent invocation, not once at process startup. This is inherent to
AgentTool's isolation model, not something this module controls; npx's own package
cache (after the first run) keeps the added cost to Node process startup (~100-300ms)
rather than a network fetch each time.
"""
from pathlib import Path

from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from mcp import StdioServerParameters

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

filesystem_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", str(DATA_DIR)],
        ),
    ),
    tool_filter=["read_file", "write_file", "list_directory"],
)
