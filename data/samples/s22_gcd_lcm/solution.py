def gcd_lcm(a, b):
    if a == 0 and b == 0:
        raise ValueError("both arguments cannot be zero")
    x = abs(a)
    y = abs(b)
    while y != 0:
        temp = y
        y = x % y
        x = temp
    g = x
    l = abs(a * b) // g
    return (g, l)
