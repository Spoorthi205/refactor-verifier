from solution import camel_to_snake

def test_basic():
    assert camel_to_snake("myVarName") == "my_var_name"

def test_empty():
    assert camel_to_snake("") == ""
