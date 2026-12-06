from app.refactor_agent import build_user_prompt, extract_code


def test_extract_code_from_fence():
    assert extract_code("text\n```python\nx = 1\n```\nbye") == "x = 1\n"


def test_extract_code_without_fence():
    assert extract_code("x = 1") == "x = 1\n"


def test_first_prompt_has_no_feedback():
    prompt = build_user_prompt("a = 1", None, None)
    assert "a = 1" in prompt and "previous attempt" not in prompt


def test_retry_prompt_includes_failure():
    prompt = build_user_prompt("a = 1", "a = 2", "1 of 3 tests failed")
    assert "a = 2" in prompt and "1 of 3 tests failed" in prompt
