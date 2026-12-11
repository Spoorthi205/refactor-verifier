"""Finding and loading samples (a folder with solution.py, test_solution.py and optional extras)."""
from app.config import SAMPLES_DIR
from app.spec import load_spec

__all__ = ["list_samples", "load_sample", "load_spec"]


def list_samples() -> list[str]:
    """Names of all sample folders, sorted."""
    return sorted(p.name for p in SAMPLES_DIR.iterdir() if p.is_dir())


def load_sample(name: str) -> tuple[str, str]:
    """Return (original code, tests code) for a sample."""
    folder = SAMPLES_DIR / name
    return (folder / "solution.py").read_text(encoding="utf-8"), (folder / "test_solution.py").read_text(encoding="utf-8")
