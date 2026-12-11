"""Load optional per-sample verification specs (differential.py and held-out oracle_tests.py)."""
from pathlib import Path

from app.config import SAMPLES_DIR


def _read_optional(path: Path) -> str | None:
    """Return file text, or None if the optional file does not exist."""
    return path.read_text(encoding="utf-8") if path.exists() else None


def load_spec(name: str) -> dict:
    """Return Hypothesis strategies (`differential_code`) and held-out `oracle_tests` for a sample."""
    folder = SAMPLES_DIR / name
    return {
        "differential_code": _read_optional(folder / "differential.py"),
        "oracle_tests": _read_optional(folder / "oracle_tests.py"),
    }
