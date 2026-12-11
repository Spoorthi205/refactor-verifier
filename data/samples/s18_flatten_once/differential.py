from hypothesis import strategies as st

CASES = {
    "flatten_once": st.tuples(
        st.lists(st.one_of(st.integers(-5, 5), st.lists(st.integers(-5, 5), max_size=3)), max_size=8)
    ),
}
