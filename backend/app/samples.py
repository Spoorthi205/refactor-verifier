"""Finding and loading samples (a folder with solution.py, test_solution.py and optional extras)."""
from pathlib import Path

from app.config import SAMPLES_DIR


def list_samples() -> list[str]:
    """Names of all sample folders, sorted."""
    return sorted(p.name for p in SAMPLES_DIR.iterdir() if p.is_dir())


def load_sample(name: str) -> tuple[str, str]:
    """Return (original code, tests code) for a sample."""
    folder = SAMPLES_DIR / name
    return (folder / "solution.py").read_text(encoding="utf-8"), (folder / "test_solution.py").read_text(encoding="utf-8")


def _read_optional(path: Path) -> str | None:
    """File text, or None if the file does not exist."""
    return path.read_text(encoding="utf-8") if path.exists() else None


def load_spec(name: str) -> dict:
    """The optional extras for a sample: Hypothesis strategies and held-out oracle tests."""
    folder = SAMPLES_DIR / name
    return {
        "differential_code": _read_optional(folder / "differential.py"),
        "oracle_tests": _read_optional(folder / "oracle_tests.py"),
    }
