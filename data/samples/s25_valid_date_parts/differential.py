from hypothesis import strategies as st

CASES = {
    "is_valid_date": st.tuples(st.integers(-2, 2100), st.integers(-1, 14), st.integers(-1, 33)),
}
