from solution import safe_get

def test_found_and_missing():
    assert safe_get({"a": {"b": 5}}, ["a", "b"]) == 5
    assert safe_get({"a": 1}, ["a", "b"], "x") == "x"
