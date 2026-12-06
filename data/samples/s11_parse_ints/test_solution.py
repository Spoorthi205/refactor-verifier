from solution import parse_ints

def test_skips_bad_pieces():
    assert parse_ints("1, x, 3,") == [1, 3]

def test_none_gives_empty_list():
    assert parse_ints(None) == []

def test_negative_numbers():
    assert parse_ints("-4,5") == [-4, 5]

def test_order_kept():
    assert parse_ints("3,1,2") == [3, 1, 2]
