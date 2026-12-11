from app.layers import verify_candidate
from app.samples import load_sample, load_spec

NAME = "s02_dedupe"
ORIGINAL, TESTS = load_sample(NAME)
REFACTORED = "def dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n"
SORTED_SET = "def dedupe(items):\n    return sorted(set(items))\n"


def _status(result):
    return {layer["name"]: layer["status"] for layer in result["layers"]}


def test_modes_run_the_right_layers():
    spec = load_spec(NAME)
    assert verify_candidate(ORIGINAL, REFACTORED, TESTS, spec, "baseline")["layers"] == []
    assert list(_status(verify_candidate(ORIGINAL, REFACTORED, TESTS, spec, "verify_only"))) == ["provided_tests"]


def test_good_candidate_passes_all_layers(monkeypatch):
    # No real LLM in tests: supplementary tests come from a fake.
    from app import layers
    monkeypatch.setattr(layers, "generate", lambda s, u: {
        "text": "```python\nfrom solution import dedupe\n\ndef test_a():\n    assert dedupe([1, 1]) == [1]\n```",
        "input_tokens": 1, "output_tokens": 1})
    result = verify_candidate(ORIGINAL, REFACTORED, TESTS, load_spec(NAME), "full")
    assert _status(result) == {"provided_tests": "passed", "supplementary_tests": "passed",
                               "differential": "passed", "change_check": "passed"}
    assert result["passed"] is True and result["feedback"] == ""


def test_differential_catches_order_change_that_weak_tests_miss():
    # Tests with only sorted inputs cannot see the order bug; the differential layer can.
    weak_tests = "from solution import dedupe\n\ndef test_sorted():\n    assert dedupe([1, 1, 2]) == [1, 2]\n"
    spec = load_spec(NAME)
    result = verify_candidate(ORIGINAL, SORTED_SET, weak_tests, spec, "verify_only")
    assert result["passed"] is True  # verify_only is fooled
    spec["supplementary_tests"] = None  # skip the LLM layer
    result = verify_candidate(ORIGINAL, SORTED_SET, weak_tests, spec, "full")
    assert _status(result)["differential"] == "failed" and result["passed"] is False
    assert "input=" in result["feedback"]  # a concrete counterexample is fed back


def test_differential_catches_input_mutation_and_type_change():
    spec = load_spec("s08_sort_scores")
    original, _ = load_sample("s08_sort_scores")
    mutating = "def top_scores(scores, n):\n    scores.sort(reverse=True)\n    return scores[:n]\n"
    from app.layers import differential_layer
    assert differential_layer(original, mutating, "", spec)["status"] == "failed"
    spec = load_spec("s03_average")
    original, _ = load_sample("s03_average")
    float_result = "def average(numbers):\n    return sum(numbers) / len(numbers) if numbers else 0\n"
    assert differential_layer(original, float_result, "", spec)["status"] == "failed"


def test_differential_skipped_without_spec():
    from app.layers import differential_layer
    assert differential_layer("x = 1", "x = 1", "", {})["status"] == "skipped"


def test_change_check_flags_noop_and_complexity_increase():
    from app.layers import change_check_layer
    noop = ORIGINAL.replace("def dedupe", '# new comment\ndef dedupe')
    assert change_check_layer(ORIGINAL, noop, "", {})["status"] == "failed"
    assert change_check_layer(ORIGINAL, "def dedupe(items):\n" + "    if items:\n        pass\n" * 6 + ORIGINAL.split("\n", 1)[1], "", {})["status"] == "failed"
    assert change_check_layer(ORIGINAL, REFACTORED, "", {})["status"] == "passed"


def test_supplementary_drops_tests_that_fail_on_original(monkeypatch):
    from app import layers
    llm_text = ("```python\nfrom solution import dedupe\n\n"
                "def test_right():\n    assert dedupe([1, 1]) == [1]\n\n"
                "def test_wrong():\n    assert dedupe([1, 1]) == [1, 1]\n```")
    monkeypatch.setattr(layers, "generate", lambda s, u: {"text": llm_text, "input_tokens": 1, "output_tokens": 1})
    spec = {}
    assert layers.supplementary_tests_layer(ORIGINAL, REFACTORED, TESTS, spec)["status"] == "passed"
    assert "test_wrong" not in spec["supplementary_tests"] and "test_right" in spec["supplementary_tests"]


def test_supplementary_skipped_when_llm_fails(monkeypatch):
    from app import layers

    def boom(s, u):
        raise RuntimeError("down")
    monkeypatch.setattr(layers, "generate", boom)
    assert layers.supplementary_tests_layer(ORIGINAL, REFACTORED, TESTS, {})["status"] == "skipped"


def test_feedback_lists_only_failing_layers_and_is_capped():
    spec = load_spec(NAME)
    spec["supplementary_tests"] = None
    result = verify_candidate(ORIGINAL, SORTED_SET, TESTS, spec, "full")
    assert "[provided_tests]" in result["feedback"] and "[change_check]" not in result["feedback"]
    assert len(result["feedback"]) <= 1500


def test_unknown_mode_rejected():
    import pytest
    with pytest.raises(ValueError):
        verify_candidate(ORIGINAL, REFACTORED, TESTS, {}, "nope")


def test_supplementary_drops_parametrized_test_if_any_case_fails_on_original(monkeypatch):
    from app import layers
    orig = "def is_adult(age, has_id):\n    if age >= 18:\n        if has_id:\n            return True\n    return False\n"
    cand = "def is_adult(age, has_id):\n    return age >= 18 and bool(has_id)\n"
    llm_text = (
        "```python\nimport pytest\nfrom solution import is_adult\n\n"
        "@pytest.mark.parametrize('age,has_id', [('18', True), (18, None)])\n"
        "def test_type_errors(age, has_id):\n    with pytest.raises(TypeError):\n        is_adult(age, has_id)\n\n"
        "def test_ok():\n    assert is_adult(20, True) is True\n```"
    )
    monkeypatch.setattr(layers, "generate", lambda s, u: {"text": llm_text, "input_tokens": 1, "output_tokens": 1})
    spec = {}
    res = layers.supplementary_tests_layer(orig, cand, "", spec)
    assert res["status"] == "passed"
    assert "test_type_errors" not in spec["supplementary_tests"] and "test_ok" in spec["supplementary_tests"]


def test_differential_fails_when_function_missing():
    from app.layers import differential_layer
    spec = load_spec("s01_word_count")
    wrong_fn = "def is_adult(age, has_id):\n    return age >= 18 and bool(has_id)\n"
    assert differential_layer(wrong_fn, wrong_fn, "", spec)["status"] == "failed"
