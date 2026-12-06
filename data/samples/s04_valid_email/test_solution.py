from solution import is_valid_email

def test_valid():
    assert is_valid_email("a@b.com") is True

def test_none_and_non_string():
    assert is_valid_email(None) is False
    assert is_valid_email(42) is False

def test_bad_shapes():
    assert is_valid_email("ab.com") is False
    assert is_valid_email("@b.com") is False
    assert is_valid_email("a@bcom") is False
    assert is_valid_email("a@.com") is False
    assert is_valid_email("a@b.") is False
    assert is_valid_email("a b@c.com") is False
    assert is_valid_email("a@@b.com") is False
