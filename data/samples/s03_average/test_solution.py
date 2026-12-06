from solution import average

def test_whole_result_is_int():
    # Trap: plain total / len gives 2.0, not 2.
    result = average([1, 2, 3])
    assert result == 2 and type(result) is int

def test_fraction():
    assert average([1, 2]) == 1.5

def test_empty_returns_int_zero():
    assert average([]) == 0 and type(average([])) is int
