from solution import clamp_percent

def test_inside():
    assert clamp_percent(42) == 42

def test_bounds():
    assert clamp_percent(-5) == 0
    assert clamp_percent(150) == 100
