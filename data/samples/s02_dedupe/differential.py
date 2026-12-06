from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "dedupe": st.tuples(st.lists(st.integers(-5, 5), max_size=15)),
}

