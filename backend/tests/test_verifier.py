import pytest

from app.layers import verify_candidate
from app.samples import load_sample, load_spec
from app.verifier import make_feedback, run_tests

CODE = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"


def test_passing_code():
    result = run_tests(CODE, TESTS, 20)
    assert result["status"] == "passed" and result["total"] == 1 and result["failed"] == 0


def test_wrong_logic_fails():
    result = run_tests("def add(a, b):\n    return a - b\n", TESTS, 20)
    assert result["status"] == "failed" and result["failed"] == 1
    assert "test_add" in make_feedback(result)


def test_syntax_error_is_error():
    assert run_tests("def add(:\n", TESTS, 20)["status"] == "error"


def test_infinite_loop_times_out():
    assert run_tests(CODE + "\nwhile True:\n    pass\n", TESTS, 3)["status"] == "timeout"


def test_passed_has_empty_feedback():
    assert make_feedback(run_tests(CODE, TESTS, 20)) == ""


def test_api_key_is_hidden_from_candidate(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret")
    code = "import os\nSEEN = os.environ.get('ANTHROPIC_API_KEY')\n"
    tests = "from solution import SEEN\n\ndef test_hidden():\n    assert SEEN is None\n"
    assert run_tests(code, tests, 20)["status"] == "passed"


# 22 known-good and known-bad candidates across logic, syntax, timeouts, no-ops, and traps.
SELF_TEST_CASES = [
    ("good_dedupe", "s02_dedupe",
     "def dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n", True),
    ("good_average", "s03_average",
     "def average(numbers):\n    if not numbers:\n        return 0\n    avg = sum(numbers) / len(numbers)\n    return int(avg) if avg.is_integer() else avg\n", True),
    ("good_discount", "s05_discount",
     "def final_price(price, is_member, quantity):\n    if price < 0 or quantity < 0:\n        raise ValueError('negative')\n    tier = 0.80 if quantity >= 10 else (0.90 if quantity >= 5 else 0.95)\n    if not is_member:\n        tier = 0.90 if quantity >= 10 else (0.95 if quantity >= 5 else 1)\n    return round(price * quantity * tier, 2)\n", True),
    ("good_divide", "s06_safe_divide",
     "def divide(a, b):\n    if b == 0:\n        raise ZeroDivisionError('b is zero')\n    return a / b\n", True),
    ("good_normalize", "s07_normalize_name",
     "def normalize_name(name):\n    return None if name is None else ' '.join(p.capitalize() for p in name.split())\n", True),
    ("good_top_scores", "s08_sort_scores",
     "def top_scores(scores, n):\n    return sorted(scores, reverse=True)[:n]\n", True),
    ("good_is_prime", "s10_is_prime",
     "def is_prime(n):\n    if n < 2:\n        return False\n    return all(n % d != 0 for d in range(2, int(n ** 0.5) + 1))\n", True),
    ("bad_dedupe_wrong_order", "s02_dedupe", "def dedupe(items):\n    return sorted(set(items))\n", False),
    ("bad_dedupe_unhashable", "s02_dedupe", "def dedupe(items):\n    return list(dict.fromkeys(items))\n", False),
    ("bad_dedupe_noop_comment", "s02_dedupe", "# comment only\n" + load_sample("s02_dedupe")[0], False),
    ("bad_dedupe_higher_complexity", "s02_dedupe",
     "def dedupe(items):\n    out = []\n    for x in items:\n        if x == 0:\n            pass\n        if x == 1:\n            pass\n        if x == 2:\n            pass\n        if x not in out:\n            out.append(x)\n    return out\n", False),
    ("bad_dedupe_syntax_error", "s02_dedupe", "def dedupe(:\n", False),
    ("bad_dedupe_infinite_loop", "s02_dedupe", "def dedupe(items):\n    while True:\n        pass\n", False),
    ("bad_dedupe_wrong_name", "s02_dedupe", "def unique(items):\n    return list(items)\n", False),
    ("bad_dedupe_wrong_arity", "s02_dedupe", "def dedupe(items, extra):\n    return items\n", False),
    ("bad_average_float_for_int", "s03_average",
     "def average(numbers):\n    return sum(numbers) / len(numbers) if numbers else 0\n", False),
    ("bad_divide_floor_div", "s06_safe_divide",
     "def divide(a, b):\n    if b == 0:\n        raise ZeroDivisionError\n    return a // b\n", False),
    ("bad_divide_returns_none_on_zero", "s06_safe_divide",
     "def divide(a, b):\n    return None if b == 0 else a / b\n", False),
    ("bad_top_scores_mutates_input", "s08_sort_scores",
     "def top_scores(scores, n):\n    scores.sort(reverse=True)\n    return scores[:n]\n", False),
    ("bad_normalize_crashes_on_none", "s07_normalize_name",
     "def normalize_name(name):\n    return ' '.join(p.capitalize() for p in name.split())\n", False),
    ("bad_discount_returns_zero_on_negative", "s05_discount",
     "def final_price(price, is_member, quantity):\n    if price < 0 or quantity < 0:\n        return 0\n    return round(price * quantity, 2)\n", False),
    ("bad_email_always_true", "s04_valid_email", "def is_valid_email(s):\n    return True\n", False),
]


@pytest.mark.parametrize("case_id,sample,candidate,expected_pass", SELF_TEST_CASES, ids=[c[0] for c in SELF_TEST_CASES])
def test_verifier_self_test_matrix(case_id: str, sample: str, candidate: str, expected_pass: bool, monkeypatch):
    from app import config
    original, tests = load_sample(sample)
    spec = load_spec(sample)
    spec["supplementary_tests"] = None  # keep self-test deterministic with no LLM calls
    if "infinite_loop" in case_id:
        monkeypatch.setattr(config, "TEST_TIMEOUT_SECONDS", 2)
        import app.layers as layers_mod
        monkeypatch.setattr(layers_mod, "TEST_TIMEOUT_SECONDS", 2)
    result = verify_candidate(original, candidate, tests, spec, "full")
    assert result["passed"] is expected_pass, f"{case_id}: {result['layers']}"
