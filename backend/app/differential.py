"""Differential testing: run original and candidate on the same generated inputs and compare."""
from app.sandbox import get_runner

# Written into the sandbox as test_differential.py. The sample's differential.py becomes cases.py.
# Strategies in CASES must produce a TUPLE of arguments, e.g. st.tuples(st.integers()).
TEMPLATE = '''
import copy

import pytest
from hypothesis import HealthCheck, given, seed, settings

import cases
import original
import solution


def _shape(value):
    """Describe the types inside a value, so 2 and 2.0 (equal but different types) differ."""
    if isinstance(value, dict):
        return ("dict", [(_shape(k), _shape(v)) for k, v in value.items()])  # key order matters
    if isinstance(value, (list, tuple)):
        return (type(value).__name__, [_shape(v) for v in value])
    return type(value).__name__


def _call(module, name, args):
    """Call one function on a private copy of the inputs; capture result, mutated inputs or error type."""
    args = copy.deepcopy(args)
    fn = getattr(module, name)  # keep outside try so a missing/renamed function always fails
    try:
        result = fn(*args)
    except Exception as error:  # compare the exception TYPE only, not its message
        return ("raised", type(error).__name__)
    return ("returned", result, args)  # args is included so input mutation is detected


@pytest.mark.parametrize("name", sorted(cases.CASES))
def test_same_behaviour(name):
    @__DECORATORS__
    @given(cases.CASES[name])
    def check(args):
        before = _call(original, name, args)
        after = _call(solution, name, args)
        message = f"input={args!r} original={before!r} candidate={after!r}"
        assert before == after and _shape(before) == _shape(after), message

    check()
'''


def build_differential_test(max_examples: int, seed_value: int | None) -> str:
    """Fill in the template. A fixed seed keeps runs repeatable; a different seed gives the oracle new inputs."""
    options = f"max_examples={max_examples}, deadline=None, database=None, suppress_health_check=[HealthCheck.too_slow]"
    if seed_value is None:
        decorators = f"settings({options}, derandomize=True)"
    else:
        decorators = f"seed({seed_value})(settings({options}))"
    return TEMPLATE.replace("__DECORATORS__", decorators)


def run_differential(original_code: str, candidate_code: str, cases_code: str,
                     max_examples: int = 100, seed_value: int | None = None, timeout: int = 60) -> dict:
    """Compare the two versions in the sandbox; returns the same result dict as run_tests."""
    files = {
        "original.py": original_code, "solution.py": candidate_code, "cases.py": cases_code,
        "test_differential.py": build_differential_test(max_examples, seed_value),
    }
    return get_runner().run_pytest(files, timeout)
