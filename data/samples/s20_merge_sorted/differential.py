from hypothesis import strategies as st

CASES = {
    "merge_sorted": st.tuples(
        st.lists(st.integers(-20, 20), max_size=10).map(sorted),
        st.lists(st.integers(-20, 20), max_size=10).map(sorted),
    ),
}
