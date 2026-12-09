from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("local_info")


@mcp.tool()
def current_utc_time() -> str:
    """Return the current UTC time in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


@mcp.tool()
def course_project_summary() -> str:
    """Return a short summary of this assignment project."""
    return (
        "This project is a CSCI 599 Assignment 1 tool-using agent with FastAPI, "
        "LangGraph memory, NVIDIA NIM, and three MCP servers: filesystem, fetch, "
        "and local_info."
    )


if __name__ == "__main__":
    mcp.run()
