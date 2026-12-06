import pytest
from solution import divide

def test_normal():
    assert divide(6, 3) == 2

def test_float_result():
    result = divide(6, 3)
    assert type(result) is float  # Trap: // would give int

def test_zero_raises():
    # Trap: must raise, not return None.
    with pytest.raises(ZeroDivisionError):
        divide(1, 0)
