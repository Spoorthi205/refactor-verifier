"""Run lifecycle: create the row, run the graph while updating it, then measure and run the oracle."""
import time
from pathlib import Path

from app.config import DB_PATH
from app.db import update_run, save_attempt
from app.graph import run_refactor
from app.metrics import compare_metrics
from app.oracle import run_oracle
from app.tool_gateway import analyze_code


def _measure(code: str) -> dict | None:
    """Metrics without the status key, or None if the code cannot be analysed (e.g. a syntax error)."""
    result = analyze_code(code)
    return None if result["status"] != "ok" else {k: v for k, v in result.items() if k != "status"}


def execute_run(run_id: int, original_code: str, tests_code: str, mode: str, max_attempts: int,
                spec: dict, db_path: Path = DB_PATH) -> None:
    """Run everything for an existing run row. Never raises: a failure is stored as status 'error'."""
    start = time.time()
    saved = 0  # how many history entries are already in the database

    def progress(state: dict) -> None:
        nonlocal saved
        for entry in state["history"][saved:]:
            save_attempt(run_id, entry, db_path)
        saved = len(state["history"])
        update_run(run_id, db_path, stage=state["stage"], attempts=state["attempt"],
                   input_tokens=state["input_tokens"], output_tokens=state["output_tokens"])

    try:
        update_run(run_id, db_path, status="running", stage="generating")
        state = run_refactor(original_code, tests_code, max_attempts, mode, spec, progress)
        update_run(run_id, db_path, stage="analyzing")
        before, after = _measure(original_code), _measure(state["final_code"])
        change = compare_metrics(before, after) if before and after else None
        update_run(
            run_id, db_path, status="finished", stage="done", verdict=state["verdict"],
            final_code=state["final_code"], attempts=state["attempt"],
            input_tokens=state["input_tokens"], output_tokens=state["output_tokens"],
            metrics={"before": before, "after": after, "change": change},
            oracle=run_oracle(original_code, state["final_code"], spec),
            duration_seconds=time.time() - start,
        )
    except Exception as error:  # the background task must not crash silently; the UI reads this
        update_run(run_id, db_path, status="error", error=f"{type(error).__name__}: {error}",
                   duration_seconds=time.time() - start)
