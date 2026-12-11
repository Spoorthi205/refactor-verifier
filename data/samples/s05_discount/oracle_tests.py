import pytest
from solution import final_price

def test_non_member_under_five_preserves_int_when_inputs_int():
    res = final_price(10, False, 4)
    assert res == 40 and type(res) is int
    with pytest.raises(ValueError):
        final_price(10, False, -2)
