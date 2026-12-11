import pytest
from solution import divide

def test_exact_division_is_still_float():
    assert type(divide(10, 2)) is float
    with pytest.raises(ZeroDivisionError):
        divide(5, 0)
