"""One place that decides how tools run: through MCP (USE_MCP=true) or by direct calls (false)."""
from app import config
from app.mcp_client import call_tool
from app.tools import safe_analyze_code, safe_run_differential, safe_run_tests


def run_tests(code: str, tests_code: str, timeout: int) -> dict:
    """Run pytest on the code in the sandbox."""
    if config.USE_MCP:
        return call_tool("test_runner", "run_tests", {"code": code, "tests_code": tests_code, "timeout": timeout})
    return safe_run_tests(code, tests_code, timeout)


def run_differential(original_code: str, candidate_code: str, cases_code: str,
                     max_examples: int = 100, seed_value: int | None = None, timeout: int = 60) -> dict:
    """Compare original and candidate on generated inputs."""
    if config.USE_MCP:
        arguments = {"original_code": original_code, "candidate_code": candidate_code, "cases_code": cases_code,
                     "max_examples": max_examples, "seed_value": seed_value, "timeout": timeout}
        return call_tool("test_runner", "run_differential", arguments)
    return safe_run_differential(original_code, candidate_code, cases_code, max_examples, seed_value, timeout)


def analyze_code(code: str) -> dict:
    """Measure complexity, maintainability and lines."""
    if config.USE_MCP:
        return call_tool("quality", "analyze_code", {"code": code})
    return safe_analyze_code(code)
