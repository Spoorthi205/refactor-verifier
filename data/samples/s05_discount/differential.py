from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "final_price": st.tuples(st.integers(-5, 50), st.booleans(), st.integers(-2, 15)),
}

