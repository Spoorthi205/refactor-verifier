"""Ablation evaluation harness: runs modes x samples x repeats, checks the oracle, and saves summaries."""
import argparse
import csv
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
# Allow running directly as `python evaluation/run_evaluation.py` from the repo root.
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import llm  # noqa: E402
from app.config import (  # noqa: E402
    EVALUATION_DIR,
    LLM_PROVIDER,
    MAX_ATTEMPTS,
    MODEL_NAME,
    SANDBOX,
    TEST_TIMEOUT_SECONDS,
    USE_MCP,
)
from app.graph import run_refactor  # noqa: E402
from app.layers import MODES  # noqa: E402
from app.oracle import run_oracle  # noqa: E402
from app.pipeline import _measure  # noqa: E402
from app.samples import list_samples, load_sample, load_spec  # noqa: E402

PRICING_PATH = ROOT_DIR / "frontend" / "src" / "config" / "pricing.json"
SETUP_LABELS = {
    "baseline": "Baseline (no checks)",
    "verify_only": "Provided tests, one try",
    "verify_retry": "Provided tests + retries",
    "full": "Full verification",
}
CSV_FIELDS = [
    "sample", "mode", "repeat", "model", "llm_provider", "use_mcp", "sandbox", "max_attempts",
    "verdict", "attempts", "attempt1_status", "retry_fixed", "behavior_preserved", "oracle_summary",
    "complexity_before", "complexity_after", "complexity_drop",
    "maintainability_before", "maintainability_after", "lines_before", "lines_after",
    "duration_seconds", "input_tokens", "output_tokens", "estimated_cost_usd", "timestamp",
]


def _utc_now() -> str:
    """Return current UTC timestamp formatted for ISO 8601 JSON fields."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _file_stamp() -> str:
    """Return compact UTC timestamp safe for output filenames."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def load_model_pricing(model: str, pricing_path: Path = PRICING_PATH) -> dict:
    """Read token prices from the single frontend config file so UI and CLI agree."""
    if pricing_path.exists():
        data = json.loads(pricing_path.read_text(encoding="utf-8"))
        return data.get("models", {}).get(model, data.get("default", {"input_per_million": 0.0, "output_per_million": 0.0}))
    return {"input_per_million": 0.0, "output_per_million": 0.0}


def estimate_cost(input_tokens: int, output_tokens: int, price: dict) -> float:
    """Estimated USD cost for a single run."""
    return (input_tokens * price["input_per_million"] + output_tokens * price["output_per_million"]) / 1_000_000


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson 95% score interval for a binomial proportion (more reliable than normal approx on small n)."""
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p)) / total + (z * z) / (4.0 * total * total))) / denom
    return round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4)


def _mean(values: list[float | int]) -> float:
    """Arithmetic mean rounded to 4 decimals, or 0.0 when empty."""
    return round(sum(values) / len(values), 4) if values else 0.0


def build_summary(rows: list[dict], modes: list[str], dataset_size: int, generated_at: str) -> dict:
    """Aggregate per-run rows into the GET /api/evaluation contract shape."""
    setups = []
    for mode in modes:
        group = [r for r in rows if r["mode"] == mode]
        if not group:
            continue
        checked = [r for r in group if r["behavior_preserved"] is not None]
        preserved = sum(1 for r in checked if r["behavior_preserved"] is True)
        rate = round(preserved / len(checked), 4) if checked else 0.0
        ci_low, ci_high = wilson_interval(preserved, len(checked))
        drops = [r["complexity_drop"] for r in group if r["complexity_drop"] is not None]
        setups.append({
            "setup": mode,
            "label": SETUP_LABELS.get(mode, mode),
            "runs": len(group),
            "behavior_preserved_rate": rate,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "avg_complexity_drop": _mean(drops),
            "avg_attempts": _mean([r["attempts"] for r in group]),
            "retry_fixed": sum(1 for r in group if r["retry_fixed"]),
            "avg_seconds": _mean([r["duration_seconds"] for r in group]),
            "avg_input_tokens": _mean([r["input_tokens"] for r in group]),
            "avg_output_tokens": _mean([r["output_tokens"] for r in group]),
        })
    return {"generated_at": generated_at, "dataset_size": dataset_size, "setups": setups}


def _write_runs(json_path: Path, csv_path: Path, metadata: dict, rows: list[dict]) -> None:
    """Save both JSON and CSV after every run so an interrupted sweep loses nothing."""
    json_path.write_text(json.dumps({"metadata": metadata, "runs": rows}, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in CSV_FIELDS})


def _resolve_resume_file(resume_arg: str, results_dir: Path) -> Path:
    """Find the runs_*.json file to resume from ('latest' picks the newest timestamp)."""
    if resume_arg != "latest":
        path = Path(resume_arg)
        if not path.exists():
            raise SystemExit(f"Resume file not found: {path}")
        return path
    candidates = sorted(results_dir.glob("runs_*.json")) if results_dir.exists() else []
    if not candidates:
        raise SystemExit(f"No runs_*.json found in {results_dir} to resume.")
    return candidates[-1]


def evaluate_one(sample: str, mode: str, repeat: int, max_attempts: int, price: dict) -> dict:
    """Run the pipeline and independent oracle once and return a flat result dict."""
    original_code, tests_code = load_sample(sample)
    spec = load_spec(sample)
    start = time.time()
    state = run_refactor(original_code, tests_code, max_attempts, mode, spec)
    duration = round(time.time() - start, 3)

    before = _measure(original_code)
    after = _measure(state["final_code"])
    oracle = run_oracle(original_code, state["final_code"], spec)
    history = state["history"]
    attempt1_status = history[0]["status"] if history else None
    retry_fixed = state["verdict"] == "accepted" and len(history) > 1 and attempt1_status != "passed"

    c_before = before["complexity_total"] if before else None
    c_after = after["complexity_total"] if after else None
    drop = (c_before - c_after) if (c_before is not None and c_after is not None) else None
    cost = round(estimate_cost(state["input_tokens"], state["output_tokens"], price), 6)

    return {
        "sample": sample,
        "mode": mode,
        "repeat": repeat,
        "model": MODEL_NAME,
        "llm_provider": LLM_PROVIDER,
        "use_mcp": USE_MCP,
        "sandbox": SANDBOX,
        "max_attempts": max_attempts,
        "verdict": state["verdict"],
        "attempts": state["attempt"],
        "attempt1_status": attempt1_status,
        "retry_fixed": retry_fixed,
        "behavior_preserved": oracle["behavior_preserved"],
        "oracle_summary": oracle["summary"],
        "complexity_before": c_before,
        "complexity_after": c_after,
        "complexity_drop": drop,
        "maintainability_before": before["maintainability"] if before else None,
        "maintainability_after": after["maintainability"] if after else None,
        "lines_before": before["lines"] if before else None,
        "lines_after": after["lines"] if after else None,
        "duration_seconds": duration,
        "input_tokens": state["input_tokens"],
        "output_tokens": state["output_tokens"],
        "estimated_cost_usd": cost,
        "timestamp": _utc_now(),
    }


def run_evaluation(
    samples: list[str],
    modes: list[str],
    repeats: int = 3,
    max_attempts: int = MAX_ATTEMPTS,
    results_dir: Path = EVALUATION_DIR,
    resume_arg: str | None = None,
) -> dict:
    """Execute the full evaluation matrix with resumability, prompt logging, and live cost output."""
    results_dir.mkdir(parents=True, exist_ok=True)
    price = load_model_pricing(MODEL_NAME)
    rows: list[dict] = []

    if resume_arg:
        runs_json = _resolve_resume_file(resume_arg, results_dir)
        stamp = runs_json.stem.removeprefix("runs_")
        payload = json.loads(runs_json.read_text(encoding="utf-8"))
        rows = payload.get("runs", [])
        metadata = payload.get("metadata", {})
        print(f"Resuming {runs_json.name} ({len(rows)} completed runs loaded)")
    else:
        stamp = _file_stamp()
        runs_json = results_dir / f"runs_{stamp}.json"
        metadata = {
            "timestamp": _utc_now(),
            "model": MODEL_NAME,
            "llm_provider": LLM_PROVIDER,
            "max_attempts": max_attempts,
            "test_timeout_seconds": TEST_TIMEOUT_SECONDS,
            "sandbox": SANDBOX,
            "use_mcp": USE_MCP,
            "repeats": repeats,
            "modes": modes,
            "samples": samples,
        }

    runs_csv = results_dir / f"runs_{stamp}.csv"
    prompts_jsonl = results_dir / f"prompts_{stamp}.jsonl"
    summary_json = results_dir / f"summary_{stamp}.json"

    done_keys = {(r["sample"], r["mode"], int(r["repeat"])) for r in rows}
    tasks = [(s, m, rep) for s in samples for m in modes for rep in range(1, repeats + 1)]
    total_tasks = len(tasks)
    running_cost = sum(r.get("estimated_cost_usd", 0.0) for r in rows)

    current_ctx = {"sample": None, "mode": None, "repeat": None}

    def log_prompt(event: dict) -> None:
        record = {**current_ctx, "model": MODEL_NAME, "timestamp": _utc_now(), **event}
        with prompts_jsonl.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")

    llm.set_trace_hook(log_prompt)
    try:
        for index, (sample, mode, rep) in enumerate(tasks, start=1):
            if (sample, mode, rep) in done_keys:
                continue
            current_ctx.update(sample=sample, mode=mode, repeat=rep)
            row = evaluate_one(sample, mode, rep, max_attempts, price)
            rows.append(row)
            done_keys.add((sample, mode, rep))
            running_cost += row["estimated_cost_usd"]
            _write_runs(runs_json, runs_csv, metadata, rows)
            print(
                f"[{index}/{total_tasks}] {sample} | {mode} | rep {rep} -> {row['verdict']} "
                f"(preserved={row['behavior_preserved']}, drop={row['complexity_drop']}, "
                f"{row['duration_seconds']:.1f}s, cost=${row['estimated_cost_usd']:.5f}, "
                f"total=${running_cost:.5f})"
            )
    finally:
        llm.set_trace_hook(None)

    unique_samples = len({r["sample"] for r in rows}) or len(samples)
    summary = build_summary(rows, list(MODES), unique_samples, _utc_now())
    summary_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved summary to {summary_json}")
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI flags for the evaluation harness."""
    parser = argparse.ArgumentParser(description="Run ablation evaluation across modes, samples, and repeats.")
    parser.add_argument("--repeats", type=int, default=3, help="Number of repeats per (sample, mode).")
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES), help="Modes to evaluate.")
    parser.add_argument("--samples", nargs="+", default=None, help="Specific sample folder names (default: all).")
    parser.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS, help="Max retry attempts per run.")
    parser.add_argument(
        "--resume",
        nargs="?",
        const="latest",
        default=None,
        help="Resume an interrupted evaluation (latest runs_*.json or a specific file path).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """CLI entry point: validate flags and run the evaluation matrix."""
    args = parse_args(argv)
    all_samples = list_samples()
    if args.samples:
        unknown = [s for s in args.samples if s not in all_samples]
        if unknown:
            raise SystemExit(f"Unknown sample(s): {', '.join(unknown)}")
        selected_samples = args.samples
    else:
        selected_samples = all_samples
    if args.repeats < 1:
        raise SystemExit("--repeats must be at least 1")
    run_evaluation(selected_samples, args.modes, args.repeats, args.max_attempts, EVALUATION_DIR, args.resume)


if __name__ == "__main__":
    main()
