from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "count_words": st.tuples(st.text(alphabet="abAB c", max_size=30)),
}

