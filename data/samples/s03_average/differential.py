from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "average": st.tuples(st.lists(st.integers(-100, 100), max_size=10)),
}

