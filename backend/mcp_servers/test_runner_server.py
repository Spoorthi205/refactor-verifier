"""MCP tool server (stdio) that runs tests in the sandbox. Started by the MCP client, not by hand."""
from mcp.server.fastmcp import FastMCP

from app.tools import safe_run_differential, safe_run_tests

mcp = FastMCP("test-runner")


@mcp.tool()
def run_tests(code: str, tests_code: str, timeout: int) -> dict:
    """Run pytest on `code` (saved as solution.py) with `tests_code` (test_solution.py)."""
    return safe_run_tests(code, tests_code, timeout)


@mcp.tool()
def run_differential(original_code: str, candidate_code: str, cases_code: str,
                     max_examples: int = 100, seed_value: int | None = None, timeout: int = 60) -> dict:
    """Compare original and candidate on Hypothesis-generated inputs (strategies come from `cases_code`)."""
    return safe_run_differential(original_code, candidate_code, cases_code, max_examples, seed_value, timeout)


if __name__ == "__main__":
    mcp.run(transport="stdio")
