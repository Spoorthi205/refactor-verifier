from solution import parse_kv

def test_basic():
    assert parse_kv("a=1; b=two; bad; =3") == {"a": "1", "b": "two"}

def test_none():
    assert parse_kv(None) == {}
