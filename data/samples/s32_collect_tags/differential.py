from hypothesis import strategies as st

CASES = {
    "collect_tags": st.tuples(
        st.lists(st.text(alphabet="abc", max_size=2), max_size=5),
        st.one_of(st.none(), st.lists(st.text(alphabet="abc", max_size=2), max_size=5)),
    ),
}
