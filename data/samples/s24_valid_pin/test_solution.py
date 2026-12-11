from solution import is_valid_pin

def test_valid():
    assert is_valid_pin("1234") is True
    assert is_valid_pin("123456") is True

def test_invalid():
    assert is_valid_pin("1111") is False
    assert is_valid_pin("12a4") is False
