"""Independent ground truth. The agent never sees these checks, so they judge every mode fairly."""
from app.config import TEST_TIMEOUT_SECONDS
from app.differential import run_differential
from app.verifier import run_tests

ORACLE_EXAMPLES = 300  # more inputs than the in-loop layer uses
ORACLE_SEED = 987654   # different from the in-loop layer, which uses derandomize=True


def run_oracle(original: str, final_code: str, spec: dict) -> dict:
    """Check final_code against hidden tests and a fresh differential run.

    Returns behavior_preserved (True/False, or None when the sample has neither check) and a summary.
    """
    checks: list[tuple[str, dict]] = []
    if spec.get("oracle_tests"):
        checks.append(("hidden tests", run_tests(final_code, spec["oracle_tests"], TEST_TIMEOUT_SECONDS)))
    if spec.get("differential_code"):
        checks.append(("differential", run_differential(
            original, final_code, spec["differential_code"],
            max_examples=ORACLE_EXAMPLES, seed_value=ORACLE_SEED, timeout=TEST_TIMEOUT_SECONDS * 2)))
    if not checks:
        return {"behavior_preserved": None, "summary": "no oracle available for this sample"}
    summary = "; ".join(f"{name}: {run['status']}" for name, run in checks)
    for _, run in checks:
        if run["status"] != "passed" and run["failures"]:
            summary += f" | first failure: {run['failures'][0]}"  # a concrete counterexample helps debugging
            break
    return {"behavior_preserved": all(run["status"] == "passed" for _, run in checks), "summary": summary}
