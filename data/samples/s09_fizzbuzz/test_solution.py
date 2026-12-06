from solution import fizzbuzz

def test_fifteen():
    out = fizzbuzz(15)
    assert out[2] == "Fizz" and out[4] == "Buzz" and out[14] == "FizzBuzz"
    assert out[0] == "1"

def test_zero():
    assert fizzbuzz(0) == []

def test_length():
    assert len(fizzbuzz(7)) == 7
