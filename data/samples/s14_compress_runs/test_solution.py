from solution import compress_runs

def test_basic():
    assert compress_runs("aaabbc") == "a3b2c1"

def test_empty():
    assert compress_runs("") == ""
