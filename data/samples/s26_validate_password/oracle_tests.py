from solution import is_strong_password

def test_short_circuit_none_and_space():
    assert is_strong_password(None) is False
    assert is_strong_password(12345678) is False
    assert is_strong_password("Abcd 1234") is False
