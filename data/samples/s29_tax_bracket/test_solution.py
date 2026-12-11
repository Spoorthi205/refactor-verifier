import pytest
from solution import compute_tax

def test_brackets():
    assert compute_tax(8000) == 0
    assert compute_tax(20000) == 1000.0
    assert compute_tax(40000) == 4000.0

def test_negative():
    with pytest.raises(ValueError):
        compute_tax(-100)
