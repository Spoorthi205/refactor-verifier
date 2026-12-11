from solution import mask_card

def test_basic():
    assert mask_card("1234-5678-9012-3456") == "****-****-****-3456"

def test_short():
    assert mask_card("1234") == "1234"
