from hypothesis import strategies as st

CASES = {
    "chunk_list": st.tuples(st.lists(st.integers(-10, 10), max_size=12), st.integers(-2, 6)),
}
