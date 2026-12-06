"""Where untrusted code runs. Two runners share one interface so callers never care which is used."""
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.config import DOCKER_IMAGE, SANDBOX

OUTPUT_LIMIT = 4000  # keep logs small so feedback and the database stay small
# -rfEp lists failed, errored and passed tests by name; COLUMNS stops pytest cutting long lines.
PYTEST_ARGS = ["-m", "pytest", "-q", "--no-header", "-rfEp", "-p", "no:cacheprovider"]


def _minimal_env() -> dict:
    """Allow-list of variables. Anything else (API keys, tokens) is simply not passed on."""
    keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP")
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    env.update(PYTHONDONTWRITEBYTECODE="1", COLUMNS="300")
    return env


def _count(pattern: str, text: str) -> int:
    """Read a number like '3 failed' from pytest's last line; 0 if absent."""
    match = re.search(pattern, text)
    return int(match.group(1)) if match else 0


def parse_result(returncode: int, output: str, duration: float) -> dict:
    """Turn pytest's exit code and text into the result dict used everywhere."""
    last_line = output.strip().splitlines()[-1] if output.strip() else ""
    failed = _count(r"(\d+) failed", last_line)
    errors = _count(r"(\d+) error", last_line)
    passed = _count(r"(\d+) passed", last_line)
    # Exit codes: 0 all passed, 1 some tests failed, anything else is a setup problem
    # (syntax error, import error, no tests collected).
    status = {0: "passed", 1: "failed"}.get(returncode, "error")
    if status == "failed" and errors and not failed:
        status = "error"  # tests errored (e.g. import failed) instead of asserting
    lines = output.splitlines()
    return {
        "status": status, "total": passed + failed + errors, "failed": failed + errors,
        "failures": [x for x in lines if x.startswith(("FAILED", "ERROR"))],
        "passed_names": [x.split()[1] for x in lines if x.startswith("PASSED ")],
        "output": output[-OUTPUT_LIMIT:], "duration": duration,
    }


def _timeout_result(timeout: int, duration: float) -> dict:
    """Result for code that did not finish in time (usually an infinite loop)."""
    return {"status": "timeout", "total": 0, "failed": 0, "failures": [], "passed_names": [],
            "output": f"Tests did not finish within {timeout} seconds (infinite loop?).",
            "duration": duration}


class SandboxRunner(ABC):
    """Runs pytest on a set of files and reports the outcome."""

    @abstractmethod
    def run_pytest(self, files: dict[str, str], timeout: int) -> dict:
        """Write `files` (name -> text) to a fresh folder, run pytest there, return the result dict."""


class SubprocessRunner(SandboxRunner):
    """Temp folder + separate process + timeout + minimal environment.

    Protects against: crashes and infinite loops (timeout), leaked API keys (env allow-list),
    leftover files (temp folder is deleted). Does NOT protect against malicious code: it can
    still read your files, use the network and use all your CPU and memory.
    """

    def run_pytest(self, files: dict[str, str], timeout: int) -> dict:
        start = time.time()
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                Path(folder, name).write_text(text, encoding="utf-8")
            try:
                proc = subprocess.run(
                    [sys.executable, *PYTEST_ARGS], cwd=folder, env=_minimal_env(),
                    # DEVNULL: never share our stdin. Under an MCP stdio server that pipe carries the
                    # protocol, and a child holding it makes the call hang.
                    stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                )
            except subprocess.TimeoutExpired:
                return _timeout_result(timeout, time.time() - start)
        return parse_result(proc.returncode, proc.stdout + proc.stderr, time.time() - start)


def docker_command(folder: str, name: str) -> list[str]:
    """Build the `docker run` command (separate function so a test can check the safety flags)."""
    return [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",             # no internet from inside
        "--memory", "256m", "--cpus", "1", "--pids-limit", "128",
        "--read-only", "--tmpfs", "/tmp",  # container filesystem cannot be changed
        "-v", f"{folder}:/work:ro", "-w", "/work",
        "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "COLUMNS=300",
        DOCKER_IMAGE, "python", *PYTEST_ARGS,
    ]


class DockerRunner(SandboxRunner):
    """Runs pytest in a throw-away container with no network and memory/CPU limits.

    Protects against: network access, reading host files, memory/CPU exhaustion, fork bombs.
    Does NOT protect against: Docker or kernel escapes, or against Docker Desktop being
    misconfigured. Slower to start than a plain subprocess.
    """

    def run_pytest(self, files: dict[str, str], timeout: int) -> dict:
        start = time.time()
        name = f"rv-sandbox-{uuid.uuid4().hex[:12]}"
        with tempfile.TemporaryDirectory() as folder:
            for file_name, text in files.items():
                Path(folder, file_name).write_text(text, encoding="utf-8")
            try:
                proc = subprocess.run(
                    docker_command(folder, name), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                    timeout=timeout, encoding="utf-8", errors="replace",
                )
            except subprocess.TimeoutExpired:
                # Killing the docker CLI does not stop the container, so stop it by name.
                subprocess.run(["docker", "kill", name], capture_output=True)
                return _timeout_result(timeout, time.time() - start)
            except FileNotFoundError:
                return {**_timeout_result(timeout, 0.0), "status": "error",
                        "output": "Docker is not installed or not on PATH."}
        return parse_result(proc.returncode, proc.stdout + proc.stderr, time.time() - start)


def get_runner() -> SandboxRunner:
    """Pick the runner from the SANDBOX setting."""
    if SANDBOX == "docker":
        return DockerRunner()
    if SANDBOX == "subprocess":
        return SubprocessRunner()
    raise ValueError(f"Unknown SANDBOX: {SANDBOX!r} (use 'subprocess' or 'docker')")
