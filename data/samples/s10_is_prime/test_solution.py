from solution import is_prime

def test_small():
    assert [n for n in range(12) if is_prime(n)] == [2, 3, 5, 7, 11]

def test_negative_and_one():
    assert is_prime(-7) is False
    assert is_prime(1) is False

def test_larger():
    assert is_prime(97) is True
    assert is_prime(91) is False
