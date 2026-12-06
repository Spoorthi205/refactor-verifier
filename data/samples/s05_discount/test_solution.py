import pytest
from solution import final_price

def test_member_tiers():
    assert final_price(10, True, 10) == 80.0
    assert final_price(10, True, 5) == 45.0
    assert final_price(10, True, 1) == 9.5

def test_non_member_tiers():
    assert final_price(10, False, 10) == 90.0
    assert final_price(10, False, 5) == 47.5
    assert final_price(10, False, 4) == 40

def test_negative_raises():
    # Trap: must raise, not return None or 0.
    with pytest.raises(ValueError):
        final_price(-1, True, 1)
    with pytest.raises(ValueError):
        final_price(1, True, -1)
