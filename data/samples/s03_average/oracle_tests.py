from solution import average

def test_exact_int_vs_float():
    res = average([10, 20, 30])
    assert res == 20 and type(res) is int
    assert average([-2, -1]) == -1.5
