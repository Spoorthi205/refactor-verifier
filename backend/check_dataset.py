"""Dataset check script: verifies every sample's original passes tests, differential spec, and oracle tests."""
import sys

from app.config import TEST_TIMEOUT_SECONDS
from app.differential import run_differential
from app.samples import list_samples, load_sample
from app.spec import load_spec
from app.verifier import run_tests


def main() -> int:
    """Check all samples and return 0 if every check passes, 1 otherwise."""
    names = list_samples()
    failures = []
    for name in names:
        original, tests = load_sample(name)
        spec = load_spec(name)
        tests_res = run_tests(original, tests, TEST_TIMEOUT_SECONDS)
        oracle_res = (
            run_tests(original, spec["oracle_tests"], TEST_TIMEOUT_SECONDS)
            if spec["oracle_tests"] else {"status": "skipped"}
        )
        diff_res = (
            run_differential(original, original, spec["differential_code"], max_examples=10)
            if spec["differential_code"] else {"status": "skipped"}
        )
        ok = (
            tests_res["status"] == "passed"
            and oracle_res["status"] in ("passed", "skipped")
            and diff_res["status"] in ("passed", "skipped")
        )
        print(f"{name:<24} tests={tests_res['status']:<7} oracle={oracle_res['status']:<7} diff={diff_res['status']}")
        if not ok:
            failures.append(name)

    print(f"\nChecked {len(names)} samples: {len(names) - len(failures)} passed, {len(failures)} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
