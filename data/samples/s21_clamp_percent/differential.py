from hypothesis import strategies as st

CASES = {
    "clamp_percent": st.tuples(st.one_of(st.integers(-50, 150), st.floats(-50, 150, allow_nan=False))),
}
