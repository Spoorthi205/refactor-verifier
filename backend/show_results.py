"""Print the stored runs as a simple table."""
import sqlite3

from app.config import DB_PATH

if not DB_PATH.exists():
    raise SystemExit("No runs.db yet. Run run_batch.py first.")
with sqlite3.connect(DB_PATH) as conn:
    rows = conn.execute(
        "SELECT id, sample, verdict, attempts, input_tokens, output_tokens, ROUND(duration_seconds, 1) "
        "FROM runs ORDER BY id"
    ).fetchall()
print(f"{'id':>3} {'sample':<22} {'verdict':<9} {'att':>3} {'in_tok':>7} {'out_tok':>7} {'secs':>6}")
for row in rows:
    print(f"{row[0]:>3} {row[1]:<22} {row[2]:<9} {row[3]:>3} {row[4]:>7} {row[5]:>7} {row[6]:>6}")
