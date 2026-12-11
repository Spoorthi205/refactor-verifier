from solution import count_words

def test_order_and_punctuation_untouched():
    assert list(count_words("zeta alpha zeta beta")) == ["zeta", "alpha", "beta"]
