from hypothesis import strategies as st

CASES = {
    "mask_card": st.tuples(st.one_of(st.none(), st.text(alphabet="0123456789- ", max_size=20))),
}
