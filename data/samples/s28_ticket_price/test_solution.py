import pytest
from solution import ticket_price

def test_child_and_adult():
    assert ticket_price(4, True, False) == 0
    assert ticket_price(25, False, False) == 180
    assert ticket_price(25, True, True) == 210

def test_bad_age():
    with pytest.raises(ValueError):
        ticket_price(-1, False, False)
