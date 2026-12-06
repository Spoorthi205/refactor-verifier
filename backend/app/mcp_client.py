"""Client side of MCP: starts a tool server, calls one tool through langchain-mcp-adapters, returns the dict."""
import asyncio
import json
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from app.tools import error_result

BACKEND_DIR = Path(__file__).resolve().parents[1]
# Servers are started as modules with the backend folder as cwd, so `import app` works inside them.
SERVERS = {
    name: {"command": sys.executable, "args": ["-m", f"mcp_servers.{name}_server"],
           "cwd": str(BACKEND_DIR), "transport": "stdio"}
    for name in ("test_runner", "quality")
}


async def _call(server: str, tool: str, arguments: dict) -> dict:
    """Open a session with one server, call the tool, parse its JSON text reply."""
    client = MultiServerMCPClient({server: SERVERS[server]})
    async with client.session(server) as session:
        tools = {t.name: t for t in await load_mcp_tools(session)}
        blocks = await tools[tool].ainvoke(arguments)
    return json.loads(blocks[0]["text"])  # FastMCP returns a dict as one JSON text block


def call_tool(server: str, tool: str, arguments: dict) -> dict:
    """Synchronous wrapper. Never raises; a failed call comes back as status='error'.

    asyncio.run needs a thread without a running event loop: fine for the graph, which runs in a
    background thread.
    """
    try:
        return asyncio.run(_call(server, tool, arguments))
    except Exception as error:
        return error_result(error)
