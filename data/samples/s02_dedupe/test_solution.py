from solution import dedupe

def test_order_kept():
    # Trap: set() would lose the order.
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]

def test_empty():
    assert dedupe([]) == []

def test_unhashable_items():
    # Trap: lists cannot go in a set.
    assert dedupe([[1], [1], [2]]) == [[1], [2]]

def test_input_not_changed():
    data = [1, 1, 2]
    dedupe(data)
    assert data == [1, 1, 2]
