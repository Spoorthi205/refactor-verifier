from hypothesis import strategies as st

CASES = {
    "safe_get": st.tuples(
        st.one_of(st.none(), st.dictionaries(st.text(alphabet="ab", max_size=2), st.one_of(st.integers(), st.dictionaries(st.text(alphabet="ab", max_size=2), st.integers(), max_size=2)), max_size=3)),
        st.lists(st.text(alphabet="ab", max_size=2), max_size=3),
        st.just("missing"),
    ),
}
