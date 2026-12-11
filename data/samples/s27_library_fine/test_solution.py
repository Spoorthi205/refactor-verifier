from solution import library_fine

def test_types():
    assert library_fine(3, "reference") == 60
    assert library_fine(3, "child") == 6
    assert library_fine(3, "regular") == 15

def test_zero():
    assert library_fine(0, "regular") == 0
