from app.db import get_run
from app.pipeline import execute_run
from app.db import create_run
from app.samples import load_sample, load_spec

NAME = "s02_dedupe"
ORIGINAL, TESTS = load_sample(NAME)
GOOD = "def dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n"


def _fake(monkeypatch, candidate):
    from app import graph
    monkeypatch.setattr(graph, "refactor", lambda o, p, f: {"candidate": candidate, "input_tokens": 3, "output_tokens": 2})


def test_run_row_is_filled_in(tmp_path, monkeypatch):
    _fake(monkeypatch, GOOD)
    db = tmp_path / "t.db"
    run_id = create_run(NAME, "verify_retry", ORIGINAL, 3, db)
    execute_run(run_id, ORIGINAL, TESTS, "verify_retry", 3, load_spec(NAME), db)
    run = get_run(run_id, db)
    assert run["status"] == "finished" and run["stage"] == "done" and run["verdict"] == "accepted"
    assert run["final_code"] == GOOD and run["input_tokens"] == 3
    assert run["metrics"]["change"]["complexity_total"] < 0  # simpler than the messy original
    assert run["oracle"]["behavior_preserved"] is True
    assert len(run["attempts_list"]) == 1


def test_failure_is_stored_not_raised(tmp_path, monkeypatch):
    from app import graph

    def boom(o, p, f):
        raise RuntimeError("llm down")
    monkeypatch.setattr(graph, "refactor", boom)
    db = tmp_path / "t.db"
    run_id = create_run(NAME, "verify_retry", ORIGINAL, 3, db)
    execute_run(run_id, ORIGINAL, TESTS, "verify_retry", 3, load_spec(NAME), db)
    run = get_run(run_id, db)
    assert run["status"] == "error" and "llm down" in run["error"]


def test_baseline_with_broken_code_is_caught_by_oracle(tmp_path, monkeypatch):
    _fake(monkeypatch, "def dedupe(items):\n    return sorted(set(items))\n")
    db = tmp_path / "t.db"
    run_id = create_run(NAME, "baseline", ORIGINAL, 3, db)
    execute_run(run_id, ORIGINAL, TESTS, "baseline", 3, load_spec(NAME), db)
    run = get_run(run_id, db)
    assert run["verdict"] == "unverified" and run["oracle"]["behavior_preserved"] is False


def test_run_batch_accepts_sample_and_mode(tmp_path, monkeypatch):
    import run_batch
    from app import config

    _fake(monkeypatch, GOOD)
    db = tmp_path / "batch.db"
    monkeypatch.setattr(config, "DB_PATH", db)
    run_batch.main([NAME, "--mode", "verify_only"])
    run = get_run(1, db)
    assert run["sample"] == NAME and run["mode"] == "verify_only"
    assert run["verdict"] == "accepted" and run["metrics"] is not None and run["oracle"]["behavior_preserved"] is True

