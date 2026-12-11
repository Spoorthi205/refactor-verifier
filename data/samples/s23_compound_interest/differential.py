from hypothesis import strategies as st

CASES = {
    "compound_amount": st.tuples(st.integers(-10, 5000), st.integers(-5, 30), st.integers(-1, 10)),
}
