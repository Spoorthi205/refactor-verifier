from solution import count_words

def test_basic():
    assert count_words("a b a") == {"a": 2, "b": 1}

def test_case_insensitive():
    assert count_words("Hi hi HI") == {"hi": 3}

def test_empty():
    assert count_words("") == {}

def test_first_seen_order():
    # Trap: dict order must follow first appearance.
    assert list(count_words("z y z x")) == ["z", "y", "x"]
