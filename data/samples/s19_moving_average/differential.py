from hypothesis import strategies as st

CASES = {
    "moving_average": st.tuples(st.lists(st.integers(-50, 50), max_size=12), st.integers(-1, 6)),
}
