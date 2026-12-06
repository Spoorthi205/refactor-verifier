from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "top_scores": st.tuples(st.lists(st.integers(-9, 9), max_size=10), st.integers(-2, 12)),
}

