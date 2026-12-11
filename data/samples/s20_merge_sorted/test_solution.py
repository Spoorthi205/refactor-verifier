from solution import merge_sorted

def test_basic():
    assert merge_sorted([1, 3], [2, 4]) == [1, 2, 3, 4]

def test_empty():
    assert merge_sorted([], [1, 2]) == [1, 2]
