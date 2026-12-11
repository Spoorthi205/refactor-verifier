from solution import safe_get

def test_short_circuit_and_none_value():
    # Trap: None stored as a real value must be returned, not replaced by default.
    assert safe_get({"a": None}, ["a"], "fallback") is None
    assert safe_get(None, ["a"], "fallback") == "fallback"
    assert safe_get({"a": 123}, ["a", "b"], "fallback") == "fallback"
