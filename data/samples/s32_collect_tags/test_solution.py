from solution import collect_tags

def test_basic():
    assert collect_tags(["a", "b"], ["b", "c"]) == ["a", "b", "c"]
