from solution import normalize_name

def test_basic():
    assert normalize_name("  jOHN   smith ") == "John Smith"

def test_none_stays_none():
    # Trap: None must be returned as None, not crash or become "".
    assert normalize_name(None) is None

def test_empty_string():
    assert normalize_name("   ") == ""
