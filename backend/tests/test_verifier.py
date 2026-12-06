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
