import pytest
from solution import shipping_cost

def test_domestic():
    assert shipping_cost(1, "IN", False) == 50
    assert shipping_cost(3, "IN", False) == 100
    assert shipping_cost(7, "IN", False) == 120

def test_international():
    assert shipping_cost(1, "US", False) == 200
    assert shipping_cost(2, "US", False) == 240

def test_express_doubles():
    assert shipping_cost(1, "IN", True) == 100

def test_bad_weight_raises():
    with pytest.raises(ValueError):
        shipping_cost(0, "IN", False)
