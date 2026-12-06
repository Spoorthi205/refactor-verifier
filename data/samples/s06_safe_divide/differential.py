from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "divide": st.tuples(st.integers(-20, 20), st.integers(-3, 3)),
}

