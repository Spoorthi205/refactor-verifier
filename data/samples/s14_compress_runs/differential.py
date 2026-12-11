from hypothesis import strategies as st

CASES = {
    "compress_runs": st.tuples(st.text(alphabet="abc", max_size=20)),
}
