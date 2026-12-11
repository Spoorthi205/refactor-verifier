from hypothesis import strategies as st

CASES = {
    "is_strong_password": st.tuples(st.one_of(st.none(), st.integers(), st.text(alphabet="aA1 ", max_size=12))),
}
