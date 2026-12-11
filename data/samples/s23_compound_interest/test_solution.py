import pytest
from solution import compound_amount

def test_two_years():
    assert compound_amount(1000, 10, 2) == 1210.0

def test_zero_years():
    assert compound_amount(500, 5, 0) == 500

def test_negative_raises():
    with pytest.raises(ValueError):
        compound_amount(-1, 5, 1)
