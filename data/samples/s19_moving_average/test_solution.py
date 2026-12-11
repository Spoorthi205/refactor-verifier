import pytest
from solution import moving_average

def test_basic():
    assert moving_average([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]

def test_short_list():
    assert moving_average([1], 3) == []

def test_bad_k():
    with pytest.raises(ValueError):
        moving_average([1, 2], 0)
