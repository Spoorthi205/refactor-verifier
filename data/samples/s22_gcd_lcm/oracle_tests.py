import pytest
from solution import gcd_lcm

def test_zero_and_negative():
    assert gcd_lcm(0, -6) == (6, 0)
    assert gcd_lcm(-12, 8) == (4, 24)
    with pytest.raises(ValueError):
        gcd_lcm(0, 0)
