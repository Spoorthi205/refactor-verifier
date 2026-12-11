from solution import slugify

def test_basic():
    assert slugify("Hello World") == "hello-world"

def test_spaces_and_punctuation():
    assert slugify("  My   Project!! ") == "my-project"
