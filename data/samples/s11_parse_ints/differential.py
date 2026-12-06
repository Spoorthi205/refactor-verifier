from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "parse_ints": st.tuples(st.one_of(st.none(), st.text(alphabet="12-, x", max_size=15))),
}

