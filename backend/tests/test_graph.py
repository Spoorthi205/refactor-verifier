import pytest

from app import graph, layers

CODE = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"
GOOD = "def add(x, y):\n    return x + y\n"
BAD = "def add(x, y):\n    return x - y\n"
EXTRA_TESTS = "```python\nfrom solution import add\n\ndef test_extra():\n    assert add(2, 2) == 4\n```"


@pytest.fixture
def fake_llm(monkeypatch):
    """Replace the LLM with a scripted list of candidates; records the feedback it receives."""
    def install(candidates):
        calls = []
        replies = iter(candidates)

        def fake_refactor(original, previous, feedback):
            calls.append(feedback)
            return {"candidate": next(replies), "input_tokens": 10, "output_tokens": 5}

        monkeypatch.setattr(graph, "refactor", fake_refactor)
        return calls
    return install


def test_accepted_first_try(fake_llm):
    fake_llm([GOOD])
    state = graph.run_refactor(CODE, TESTS, 3)
    assert state["verdict"] == "accepted" and state["attempt"] == 1
    assert state["final_code"] == GOOD


def test_retry_then_accept_gets_feedback(fake_llm):
    calls = fake_llm([BAD, GOOD])
    state = graph.run_refactor(CODE, TESTS, 3)
    assert state["verdict"] == "accepted" and state["attempt"] == 2
    assert [h["status"] for h in state["history"]] == ["failed", "passed"]
    assert calls[0] is None and "test_add" in calls[1]  # failure details were fed back
    assert state["input_tokens"] == 20 and state["output_tokens"] == 10


def test_all_fail_keeps_original(fake_llm):
    fake_llm([BAD, BAD])
    state = graph.run_refactor(CODE, TESTS, 2)
    assert state["verdict"] == "rejected" and state["attempt"] == 2
    assert state["final_code"] == CODE


def test_baseline_never_verifies(fake_llm):
    fake_llm([BAD])
    state = graph.run_refactor(CODE, TESTS, 3, mode="baseline")
    assert state["verdict"] == "unverified" and state["final_code"] == BAD and state["attempt"] == 1


def test_verify_only_does_not_retry(fake_llm):
    fake_llm([BAD, GOOD])
    state = graph.run_refactor(CODE, TESTS, 3, mode="verify_only")
    assert state["verdict"] == "rejected" and state["attempt"] == 1 and state["final_code"] == CODE


def test_full_mode_rejects_noop_and_caches_supplementary_tests(fake_llm, monkeypatch):
    llm_calls = []

    def fake_generate(system, user):
        llm_calls.append(1)
        return {"text": EXTRA_TESTS, "input_tokens": 7, "output_tokens": 3}

    monkeypatch.setattr(layers, "generate", fake_generate)
    calls = fake_llm([CODE, GOOD])  # attempt 1 is a no-op
    state = graph.run_refactor(CODE, TESTS, 3, mode="full")
    assert state["verdict"] == "accepted" and state["attempt"] == 2
    assert "[change_check]" in calls[1]
    assert len(llm_calls) == 1  # supplementary tests generated once, reused on the retry
    assert state["input_tokens"] == 20 + 7  # their tokens are counted in the run
    assert [layer["name"] for layer in state["history"][0]["layers"]] == [
        "provided_tests", "supplementary_tests", "differential", "change_check"]


def test_progress_callback_sees_each_stage(fake_llm):
    fake_llm([GOOD])
    stages = []
    graph.run_refactor(CODE, TESTS, 3, progress=lambda state: stages.append(state["stage"]))
    assert stages == ["generating", "verifying", "analyzing"]
