from solution import dedupe

def test_preserves_order_and_unhashables():
    data = [{"a": 1}, {"a": 1}, {"b": 2}]
    assert dedupe(data) == [{"a": 1}, {"b": 2}]
    assert data == [{"a": 1}, {"a": 1}, {"b": 2}]
