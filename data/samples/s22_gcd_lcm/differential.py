from hypothesis import strategies as st

CASES = {
    "gcd_lcm": st.tuples(st.integers(-50, 50), st.integers(-50, 50)),
}
