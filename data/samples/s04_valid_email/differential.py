from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "is_valid_email": st.tuples(st.one_of(st.none(), st.integers(), st.text(alphabet="ab@. ", max_size=12))),
}

