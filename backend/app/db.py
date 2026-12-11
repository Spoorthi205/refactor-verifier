"""SQLite storage for runs and their attempts (standard library only)."""
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.config import DB_PATH, MODEL_NAME

# Version 1 schema, exactly as Week 1 created it.
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sample TEXT,
    model TEXT NOT NULL,
    verdict TEXT,
    attempts INTEGER NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    duration_seconds REAL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    attempt_no INTEGER NOT NULL,
    candidate_code TEXT,
    status TEXT,
    feedback TEXT,
    test_seconds REAL
);
"""

# Version 2 additions. The migration adds whichever of these a table is missing, so old data survives.
# `mode` is not in the brief's column list, but the Run object needs it.
NEW_COLUMNS = {
    "runs": {"mode": "TEXT", "status": "TEXT", "stage": "TEXT", "original_code": "TEXT", "final_code": "TEXT",
             "metrics": "TEXT", "oracle": "TEXT", "max_attempts": "INTEGER", "error": "TEXT"},
    "attempts": {"layers": "TEXT"},
}
JSON_COLUMNS = ("metrics", "oracle", "layers")  # stored as JSON text
UPDATABLE = set(NEW_COLUMNS["runs"]) | {"verdict", "attempts", "input_tokens", "output_tokens", "duration_seconds"}


@contextmanager
def _connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, and always close it (Windows cannot delete open files)."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def migrate(conn: sqlite3.Connection) -> None:
    """Add any missing v2 column. Safe to run on every start."""
    for table, columns in NEW_COLUMNS.items():
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        for name, column_type in columns.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {column_type}")
    # Week 1 rows were all complete runs; give them a status so the UI treats them like new ones.
    conn.execute("UPDATE runs SET status = 'finished', stage = 'done' WHERE status IS NULL AND verdict IS NOT NULL")


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the tables if needed, then bring an older database up to date."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA)
        migrate(conn)


def create_run(sample: str | None, mode: str, original_code: str, max_attempts: int,
               db_path: Path = DB_PATH) -> int:
    """Insert a queued run as soon as a request arrives; returns its id."""
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO runs (sample, model, mode, status, original_code, max_attempts, attempts, input_tokens, output_tokens)"
            " VALUES (?, ?, ?, 'queued', ?, ?, 0, 0, 0)",
            (sample, MODEL_NAME, mode, original_code, max_attempts),
        )
        return cur.lastrowid


def update_run(run_id: int, db_path: Path = DB_PATH, **fields) -> None:
    """Update some columns of a run. Dict values (metrics, oracle) are stored as JSON text."""
    unknown = set(fields) - UPDATABLE
    if unknown:  # column names are inserted into SQL text, so only allow known ones
        raise ValueError(f"Cannot update columns: {sorted(unknown)}")
    values = [json.dumps(v) if k in JSON_COLUMNS and v is not None else v for k, v in fields.items()]
    assignments = ", ".join(f"{name} = ?" for name in fields)
    with _connect(db_path) as conn:
        conn.execute(f"UPDATE runs SET {assignments} WHERE id = ?", [*values, run_id])


def save_attempt(run_id: int, entry: dict, db_path: Path = DB_PATH) -> None:
    """Store one attempt (called as soon as it finishes so the UI can show it)."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO attempts (run_id, attempt_no, candidate_code, status, feedback, test_seconds, layers)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (run_id, entry["attempt_no"], entry["candidate_code"], entry["status"], entry["feedback"],
             entry["test_seconds"], json.dumps(entry.get("layers", []))),
        )


def get_run(run_id: int, db_path: Path = DB_PATH) -> dict | None:
    """A run with its attempts (JSON columns parsed), or None if the id does not exist."""
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        run = dict(row)
        attempts = [dict(a) for a in conn.execute("SELECT * FROM attempts WHERE run_id = ? ORDER BY attempt_no", (run_id,))]
    for item in [run, *attempts]:
        for column in JSON_COLUMNS:
            if item.get(column):
                item[column] = json.loads(item[column])
    run["attempts_list"] = attempts  # `attempts` is already the count column
    return run


def list_runs(limit: int, offset: int, db_path: Path = DB_PATH) -> tuple[int, list[dict]]:
    """One page of runs, newest first, plus the total number of runs."""
    with _connect(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        rows = [dict(r) for r in conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))]
    for row in rows:
        row["metrics"] = json.loads(row["metrics"]) if row["metrics"] else None
    return total, rows


def save_run(state: dict, sample: str | None, duration: float, db_path: Path = DB_PATH) -> int:
    """Store a finished run in one go (used by the Week 1 batch script); returns the new run id."""
    run_id = create_run(sample, state.get("mode", "verify_retry"), state["original_code"],
                        state["max_attempts"], db_path)
    update_run(run_id, db_path, status="finished", stage="done", verdict=state["verdict"],
               final_code=state["final_code"], attempts=state["attempt"], input_tokens=state["input_tokens"],
               output_tokens=state["output_tokens"], duration_seconds=duration)
    for entry in state["history"]:
        save_attempt(run_id, entry, db_path)
    return run_id
