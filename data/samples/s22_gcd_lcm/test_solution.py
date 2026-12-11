from solution import gcd_lcm

def test_basic():
    assert gcd_lcm(12, 18) == (6, 36)

def test_coprime():
    assert gcd_lcm(7, 5) == (1, 35)
