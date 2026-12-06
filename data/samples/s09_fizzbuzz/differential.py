from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "fizzbuzz": st.tuples(st.integers(-3, 40)),
}

