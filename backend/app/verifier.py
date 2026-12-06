"""Runs the tests against a candidate. The verdict comes from pytest, never from the LLM."""
from app.sandbox import get_runner


def run_tests(code: str, tests_code: str, timeout: int) -> dict:
    """Run pytest on the code (as solution.py) and tests (as test_solution.py) in the sandbox.

    Returns status (passed/failed/timeout/error), total, failed, failures,
    passed_names, output and duration.
    """
    return get_runner().run_pytest({"solution.py": code, "test_solution.py": tests_code}, timeout)


def make_feedback(result: dict) -> str:
    """Turn a failed result into short text the LLM can act on."""
    if result["status"] == "passed":
        return ""
    if result["status"] == "timeout":
        return result["output"]
    lines = result["failures"][:10] or [result["output"][-1500:]]
    header = f"{result['failed']} of {result['total']} tests failed ({result['status']}):"
    return header + "\n" + "\n".join(lines)
