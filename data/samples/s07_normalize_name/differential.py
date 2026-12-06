from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "normalize_name": st.tuples(st.one_of(st.none(), st.text(alphabet="aBc dE", max_size=15))),
}

