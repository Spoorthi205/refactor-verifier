"""Tool logic shared by the MCP servers and the direct path.

Every function returns a plain JSON-serialisable dict and never raises: errors come back as a status.
"""
from app.differential import run_differential
from app.metrics import analyze_code
from app.verifier import run_tests


def error_result(error: Exception) -> dict:
    """Result for a tool that crashed. Has the keys of a sandbox result plus `error`, so callers need no special case."""
    message = f"{type(error).__name__}: {error}"
    return {"status": "error", "total": 0, "failed": 0, "failures": [], "passed_names": [],
            "output": message, "error": message, "duration": 0.0}


def safe_run_tests(code: str, tests_code: str, timeout: int) -> dict:
    """run_tests that reports problems as status='error' instead of raising."""
    try:
        return run_tests(code, tests_code, timeout)
    except Exception as error:
        return error_result(error)


def safe_run_differential(original_code: str, candidate_code: str, cases_code: str,
                          max_examples: int = 100, seed_value: int | None = None, timeout: int = 60) -> dict:
    """run_differential that reports problems as status='error' instead of raising."""
    try:
        return run_differential(original_code, candidate_code, cases_code, max_examples, seed_value, timeout)
    except Exception as error:
        return error_result(error)


def safe_analyze_code(code: str) -> dict:
    """Metrics plus status='ok', or status='error' with a message (e.g. a syntax error)."""
    try:
        return {"status": "ok", **analyze_code(code)}
    except Exception as error:
        return {"status": "error", "error": f"{type(error).__name__}: {error}"}
