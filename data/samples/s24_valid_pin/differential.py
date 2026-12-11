from hypothesis import strategies as st

CASES = {
    "is_valid_pin": st.tuples(st.one_of(st.none(), st.integers(), st.text(alphabet="012a", max_size=8))),
}
