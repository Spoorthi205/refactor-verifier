from app.oracle import run_oracle
from app.samples import load_sample, load_spec

NAME = "s02_dedupe"
ORIGINAL, _ = load_sample(NAME)
GOOD = "def dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n"
BAD = "def dedupe(items):\n    return sorted(set(items))\n"


def test_oracle_accepts_equivalent_code():
    assert run_oracle(ORIGINAL, GOOD, load_spec(NAME))["behavior_preserved"] is True


def test_oracle_rejects_changed_behaviour_with_counterexample():
    result = run_oracle(ORIGINAL, BAD, load_spec(NAME))
    assert result["behavior_preserved"] is False and "first failure" in result["summary"]


def test_oracle_uses_hidden_tests():
    spec = {"oracle_tests": "from solution import dedupe\n\ndef test_hidden():\n    assert dedupe([2, 2, 1]) == [2, 1]\n"}
    assert run_oracle(ORIGINAL, GOOD, spec)["behavior_preserved"] is True
    assert run_oracle(ORIGINAL, BAD, spec)["behavior_preserved"] is False


def test_oracle_without_any_check_is_unknown():
    assert run_oracle(ORIGINAL, GOOD, {})["behavior_preserved"] is None
