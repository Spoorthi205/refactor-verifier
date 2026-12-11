"""Refactor one sample or all samples with the real LLM and store full v2 runs in runs.db."""
import argparse

from app import config
from app.db import create_run, get_run
from app.layers import MODES
from app.pipeline import execute_run
from app.samples import list_samples, load_sample
from app.spec import load_spec


def main(argv: list[str] | None = None) -> None:
    """Run refactoring for one sample (if passed) or every sample in data/samples/."""
    parser = argparse.ArgumentParser(description="Run refactoring pipeline on one or all samples.")
    parser.add_argument("sample", nargs="?", default=None, help="Optional sample folder name (default: all).")
    parser.add_argument("--mode", choices=MODES, default="verify_retry", help="Verification mode.")
    parser.add_argument("--max-attempts", type=int, default=config.MAX_ATTEMPTS, help="Maximum retry attempts.")
    args = parser.parse_args(argv)

    available = list_samples()
    if args.sample is not None:
        if args.sample not in available:
            raise SystemExit(f"Unknown sample {args.sample!r}. Available: {', '.join(available[:5])} ...")
        targets = [args.sample]
    else:
        targets = available

    for name in targets:
        code, tests = load_sample(name)
        spec = load_spec(name)
        run_id = create_run(name, args.mode, code, args.max_attempts, config.DB_PATH)
        execute_run(run_id, code, tests, args.mode, args.max_attempts, spec, config.DB_PATH)
        run = get_run(run_id, config.DB_PATH)
        preserved = run["oracle"]["behavior_preserved"] if run and run.get("oracle") else None
        print(
            f"{name} ({args.mode}): {run['verdict']} after {run['attempts']} attempt(s) "
            f"[preserved={preserved}, run {run_id}]"
        )


if __name__ == "__main__":
    main()
