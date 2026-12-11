from hypothesis import strategies as st

CASES = {
    "camel_to_snake": st.tuples(st.text(alphabet="abAB_", max_size=15)),
}
