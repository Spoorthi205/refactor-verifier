import sys

import pytest

from app import config, mcp_client, tool_gateway
from app.layers import verify_candidate
from app.mcp_client import call_tool
from app.samples import load_sample
from app.spec import load_spec

CODE = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"
WRONG = "def add(a, b):\n    return a - b\n"
CASES = "from hypothesis import strategies as st\n\nCASES = {'add': st.tuples(st.integers(), st.integers())}\n"
STABLE_KEYS = ("status", "total", "failed", "failures", "passed_names")  # output/duration contain timings


def _stable(result):
    return {key: result[key] for key in STABLE_KEYS}


def test_tools_never_raise_on_bad_input():
    assert call_tool("quality", "analyze_code", {"code": "def ("})["status"] == "error"
    assert call_tool("quality", "no_such_tool", {})["status"] == "error"  # even a broken call returns a status


def test_test_runner_server_tools():
    assert call_tool("test_runner", "run_tests", {"code": CODE, "tests_code": TESTS, "timeout": 20})["status"] == "passed"
    differential = call_tool("test_runner", "run_differential", {
        "original_code": CODE, "candidate_code": WRONG, "cases_code": CASES, "max_examples": 20, "timeout": 40})
    assert differential["status"] == "failed"


def test_quality_server_tool():
    result = call_tool("quality", "analyze_code", {"code": CODE})
    assert result["status"] == "ok" and result["complexity_total"] == 1


def test_mcp_and_direct_paths_give_identical_results(monkeypatch):
    def gateway_results():
        return {
            "pass": _stable(tool_gateway.run_tests(CODE, TESTS, 20)),
            "fail": _stable(tool_gateway.run_tests(WRONG, TESTS, 20)),
            "diff": _stable(tool_gateway.run_differential(CODE, WRONG, CASES, max_examples=20, timeout=40)),
            "metrics": tool_gateway.analyze_code(CODE),
            "bad_metrics": tool_gateway.analyze_code("def ("),
        }

    def whole_verification():
        original, tests = load_sample("s02_dedupe")
        candidate = "def dedupe(items):\n    return sorted(set(items))\n"
        spec = load_spec("s02_dedupe")
        spec["supplementary_tests"] = None  # no LLM in this test
        return verify_candidate(original, candidate, tests, spec, "full")

    monkeypatch.setattr(config, "USE_MCP", False)
    direct, direct_full = gateway_results(), whole_verification()
    monkeypatch.setattr(config, "USE_MCP", True)
    via_mcp, mcp_full = gateway_results(), whole_verification()
    assert direct == via_mcp
    assert direct_full == mcp_full
    assert direct["pass"]["status"] == "passed" and direct_full["passed"] is False  # not trivially equal


def test_crashed_and_slow_mcp_server_return_clear_errors(monkeypatch):
    bad = {**mcp_client.SERVERS, "broken": {"command": sys.executable, "args": ["-c", "import sys; sys.exit(1)"],
                                            "cwd": str(mcp_client.BACKEND_DIR), "transport": "stdio"}}
    monkeypatch.setattr(mcp_client, "SERVERS", bad)
    crashed = call_tool("broken", "anything", {}, timeout=5)
    assert crashed["status"] == "error" and crashed["error"]

    async def hang(server, tool, arguments):
        import asyncio
        await asyncio.sleep(5)
        return {}

    monkeypatch.setattr(mcp_client, "_call", hang)
    slow = call_tool("quality", "analyze_code", {"code": CODE}, timeout=0.05)
    assert slow["status"] == "error" and "TimeoutError" in slow["error"]
