def divide(a, b):
    if b == 0:
        raise ZeroDivisionError("b is zero")
    r = a / b
    return r
