"""MCP tool server (stdio) that measures code quality. Started by the MCP client, not by hand."""
from mcp.server.fastmcp import FastMCP

from app.tools import safe_analyze_code

mcp = FastMCP("quality")


@mcp.tool()
def analyze_code(code: str) -> dict:
    """Return complexity_total, complexity_max, maintainability and lines for a Python module."""
    return safe_analyze_code(code)


if __name__ == "__main__":
    mcp.run(transport="stdio")
