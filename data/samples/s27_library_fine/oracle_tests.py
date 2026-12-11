import pytest
from solution import library_fine

def test_caps_and_negative_raises():
    assert library_fine(30, "reference") == 500
    assert library_fine(30, "child") == 50
    assert library_fine(100, "regular") == 200
    with pytest.raises(ValueError):
        library_fine(-1, "regular")
