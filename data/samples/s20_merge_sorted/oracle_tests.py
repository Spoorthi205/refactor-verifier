from solution import merge_sorted

def test_keeps_duplicates_and_does_not_mutate():
    a = [1, 2]
    b = [2, 3]
    assert merge_sorted(a, b) == [1, 2, 2, 3]
    assert a == [1, 2] and b == [2, 3]
