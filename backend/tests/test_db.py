import sqlite3

from app.db import create_run, get_run, init_db, save_attempt, save_run, update_run

STATE = {
    "verdict": "accepted", "attempt": 1, "input_tokens": 10, "output_tokens": 5, "max_attempts": 3,
    "original_code": "a", "final_code": "b", "mode": "full",
    "history": [{"attempt_no": 1, "candidate_code": "x", "status": "passed", "feedback": "", "test_seconds": 0.1}],
}
WEEK1_SCHEMA = """
CREATE TABLE runs (id INTEGER PRIMARY KEY AUTOINCREMENT, sample TEXT, model TEXT NOT NULL, verdict TEXT,
    attempts INTEGER NOT NULL, input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL,
    duration_seconds REAL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE attempts (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER NOT NULL, attempt_no INTEGER NOT NULL,
    candidate_code TEXT, status TEXT, feedback TEXT, test_seconds REAL);
"""


def test_migration_keeps_week1_data(tmp_path):
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.executescript(WEEK1_SCHEMA)
    conn.execute("INSERT INTO runs (sample, model, verdict, attempts, input_tokens, output_tokens) VALUES ('s01','m','accepted',1,5,6)")
    conn.commit()
    conn.close()
    init_db(db)
    init_db(db)  # running twice must be harmless
    run = get_run(1, db)
    assert run["sample"] == "s01" and run["verdict"] == "accepted" and run["input_tokens"] == 5
    assert run["status"] == "finished" and run["metrics"] is None


def test_run_is_created_then_updated(tmp_path):
    db = tmp_path / "t.db"
    run_id = create_run("s01", "full", "code", 3, db)
    assert get_run(run_id, db)["status"] == "queued"
    update_run(run_id, db, status="running", stage="verifying", metrics={"before": {"lines": 4}})
    save_attempt(run_id, {**STATE["history"][0], "layers": [{"name": "provided_tests", "status": "passed"}]}, db)
    run = get_run(run_id, db)
    assert run["stage"] == "verifying" and run["metrics"] == {"before": {"lines": 4}}
    assert run["attempts_list"][0]["layers"][0]["name"] == "provided_tests"


def test_update_rejects_unknown_column(tmp_path):
    import pytest
    db = tmp_path / "t.db"
    run_id = create_run("s01", "full", "code", 3, db)
    with pytest.raises(ValueError):
        update_run(run_id, db, id=99)


def test_save_run_week1_style(tmp_path):
    db = tmp_path / "t.db"
    run = get_run(save_run(STATE, "s01", 1.5, db), db)
    assert run["verdict"] == "accepted" and run["status"] == "finished" and len(run["attempts_list"]) == 1


def test_missing_run_is_none(tmp_path):
    db = tmp_path / "t.db"
    init_db(db)
    assert get_run(42, db) is None
