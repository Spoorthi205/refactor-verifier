from solution import is_strong_password

def test_strong():
    assert is_strong_password("Abcd1234") is True

def test_weak():
    assert is_strong_password("short1A") is False
    assert is_strong_password("alllower1") is False
