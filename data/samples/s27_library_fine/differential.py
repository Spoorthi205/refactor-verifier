from hypothesis import strategies as st

CASES = {
    "library_fine": st.tuples(st.integers(-2, 40), st.sampled_from(["reference", "child", "regular"])),
}
