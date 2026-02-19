import sys
from fastmcp import FastMCP
from core.triage_engine import triage

mcp = FastMCP("incident-triage-copilot")

@mcp.tool()
def triage_incident(text: str) -> dict:
    """Analyze an incident (logs/stacktrace) and return category, hypotheses, runbook, and suggested fixes."""
    return triage(text)

@mcp.tool()
def ping() -> dict:
    return {"ok": True}

if __name__ == "__main__":
    # Avoid stdout logs for stdio MCP servers.
    print("Starting MCP server (stdio)...", file=sys.stderr)
    mcp.run()
