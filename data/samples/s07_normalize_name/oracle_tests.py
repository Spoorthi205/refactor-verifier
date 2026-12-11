from solution import normalize_name

def test_none_and_whitespace():
    assert normalize_name(None) is None
    assert normalize_name("  aLIce   mARIA ") == "Alice Maria"
