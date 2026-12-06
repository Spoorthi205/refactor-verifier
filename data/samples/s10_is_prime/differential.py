from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "is_prime": st.tuples(st.integers(-5, 300)),
}

