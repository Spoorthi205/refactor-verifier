"""Measure how much of each original solution.py its own tests cover."""
import re
import subprocess
import sys

from app.config import SAMPLES_DIR, TEST_TIMEOUT_SECONDS
from app.samples import list_samples

for name in list_samples():
    folder = SAMPLES_DIR / name
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--cov=solution", "--cov-report=term"],
        cwd=folder, capture_output=True, text=True, timeout=TEST_TIMEOUT_SECONDS,
    )
    match = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", proc.stdout)
    print(f"{name}: {match.group(1) + '%' if match else 'unknown'}")

