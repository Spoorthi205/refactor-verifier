from solution import is_valid_date

def test_normal_and_leap():
    assert is_valid_date(2024, 2, 29) is True
    assert is_valid_date(1900, 2, 29) is False
    assert is_valid_date(2000, 2, 29) is True

def test_bad_month_or_day():
    assert is_valid_date(2024, 13, 1) is False
    assert is_valid_date(2024, 4, 31) is False
