"""Tests for the ablation evaluation harness (using a fake LLM so no API credits are spent)."""
import csv
import importlib.util
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app import config, llm
from app.main import create_app

EVAL_SCRIPT = Path(__file__).resolve().parents[2] / "evaluation" / "run_evaluation.py"
SPEC = importlib.util.spec_from_file_location("run_evaluation", EVAL_SCRIPT)
eval_mod = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(eval_mod)

SUMMARY_KEYS = {"generated_at", "dataset_size", "setups"}
SETUP_KEYS = {
    "setup", "label", "runs", "behavior_preserved_rate", "ci_low", "ci_high",
    "avg_complexity_drop", "avg_attempts", "retry_fixed", "avg_seconds",
    "avg_input_tokens", "avg_output_tokens",
}


def test_wilson_interval_bounds():
    assert eval_mod.wilson_interval(0, 0) == (0.0, 0.0)
    low, high = eval_mod.wilson_interval(9, 10)
    assert 0.5 < low < 0.9 < high <= 1.0
    assert eval_mod.wilson_interval(10, 10)[1] == 1.0
    assert eval_mod.wilson_interval(0, 10)[0] == 0.0


def test_build_summary_counts_retry_fixed_and_drops():
    rows = [
        {"sample": "s1", "mode": "verify_retry", "repeat": 1, "verdict": "accepted", "attempts": 2,
         "retry_fixed": True, "behavior_preserved": True, "complexity_drop": 2,
         "duration_seconds": 3.0, "input_tokens": 100, "output_tokens": 50},
        {"sample": "s2", "mode": "verify_retry", "repeat": 1, "verdict": "rejected", "attempts": 3,
         "retry_fixed": False, "behavior_preserved": True, "complexity_drop": 0,
         "duration_seconds": 5.0, "input_tokens": 200, "output_tokens": 100},
    ]
    summary = eval_mod.build_summary(rows, ["baseline", "verify_retry"], 2, "2026-12-07T00:00:00Z")
    assert len(summary["setups"]) == 1
    s = summary["setups"][0]
    assert set(s) == SETUP_KEYS
    assert s["runs"] == 2 and s["behavior_preserved_rate"] == 1.0
    assert s["retry_fixed"] == 1 and s["avg_complexity_drop"] == 1.0 and s["avg_attempts"] == 2.5


def test_run_evaluation_outputs_prompt_logs_resumes_and_serves_api(tmp_path, monkeypatch):
    # Fake the provider inside llm.py so set_trace_hook still logs prompts and outputs.
    bad = "```python\ndef dedupe(items):\n    return sorted(set(items))\n```"
    good = "```python\ndef dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n```"
    # Call 1 = baseline (bad); call 2 = verify_retry attempt 1 (bad); call 3 = verify_retry attempt 2 (good).
    answers = iter([bad, bad, good])
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(llm, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(llm, "_generate_gemini", lambda s, u, m: {
        "text": next(answers), "input_tokens": 100, "output_tokens": 50,
    })

    # First run: only baseline on s02_dedupe (1 repeat).
    eval_mod.run_evaluation(["s02_dedupe"], ["baseline"], repeats=1, max_attempts=2, results_dir=tmp_path)
    runs_files = list(tmp_path.glob("runs_*.json"))
    assert len(runs_files) == 1
    first_data = json.loads(runs_files[0].read_text(encoding="utf-8"))
    assert len(first_data["runs"]) == 1 and first_data["runs"][0]["mode"] == "baseline"

    # Resume the same run expanding modes to include verify_retry (skips baseline, runs verify_retry).
    summary = eval_mod.run_evaluation(
        ["s02_dedupe"], ["baseline", "verify_retry"], repeats=1, max_attempts=2,
        results_dir=tmp_path, resume_arg="latest",
    )
    assert set(summary) == SUMMARY_KEYS
    setups = {s["setup"]: s for s in summary["setups"]}
    assert set(setups) == {"baseline", "verify_retry"}
    assert setups["verify_retry"]["retry_fixed"] == 1
    assert setups["verify_retry"]["behavior_preserved_rate"] == 1.0

    # Check CSV, prompt logs, and FastAPI GET /api/evaluation compatibility.
    csv_rows = list(csv.DictReader(next(tmp_path.glob("runs_*.csv")).open(encoding="utf-8")))
    assert len(csv_rows) == 2
    prompt_lines = [json.loads(line) for line in next(tmp_path.glob("prompts_*.jsonl")).read_text(encoding="utf-8").splitlines()]
    assert len(prompt_lines) == 3 and all("user_prompt" in p and "response_text" in p for p in prompt_lines)

    client = TestClient(create_app(tmp_path / "t.db", tmp_path / "no-dist", tmp_path))
    api_eval = client.get("/api/evaluation")
    assert api_eval.status_code == 200 and api_eval.json() == summary
