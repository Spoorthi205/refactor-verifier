"""Checks that the sample dataset meets count, structure, and passing-original requirements."""
import ast
from pathlib import Path

import pytest

from app.config import SAMPLES_DIR, TEST_TIMEOUT_SECONDS
from app.differential import run_differential
from app.samples import list_samples, load_sample, load_spec
from app.verifier import run_tests


def test_dataset_size_and_files():
    names = list_samples()
    assert 30 <= len(names) <= 40
    oracle_count = 0
    for name in names:
        folder = SAMPLES_DIR / name
        assert (folder / "solution.py").exists(), f"{name} missing solution.py"
        assert (folder / "test_solution.py").exists(), f"{name} missing test_solution.py"
        assert (folder / "differential.py").exists(), f"{name} missing differential.py"
        if (folder / "oracle_tests.py").exists():
            oracle_count += 1
    assert oracle_count >= 10


def test_differential_specs_reference_real_functions():
    for name in list_samples():
        original, _ = load_sample(name)
        spec = load_spec(name)
        defined = {
            node.name for node in ast.parse(original).body
            if isinstance(node, ast.FunctionDef)
        }
        diff_tree = ast.parse(spec["differential_code"])
        cases_dict = next(
            stmt.value for stmt in diff_tree.body
            if isinstance(stmt, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "CASES" for t in stmt.targets)
        )
        keys = {ast.literal_eval(k) for k in cases_dict.keys}
        assert keys and keys.issubset(defined), f"{name}: CASES keys {keys} not in {defined}"


@pytest.mark.parametrize("name", list_samples())
def test_original_passes_its_tests_and_oracle(name: str):
    original, tests = load_sample(name)
    spec = load_spec(name)
    assert run_tests(original, tests, TEST_TIMEOUT_SECONDS)["status"] == "passed"
    if spec["oracle_tests"]:
        assert run_tests(original, spec["oracle_tests"], TEST_TIMEOUT_SECONDS)["status"] == "passed"
    assert run_differential(original, original, spec["differential_code"], max_examples=10)["status"] == "passed"
