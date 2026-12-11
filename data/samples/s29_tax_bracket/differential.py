from hypothesis import strategies as st

CASES = {
    "compute_tax": st.tuples(st.integers(-500, 60000)),
}
