from hypothesis import strategies as st

CASES = {
    "slugify": st.tuples(st.one_of(st.none(), st.text(alphabet="abcABC 12-!_", max_size=25))),
}
