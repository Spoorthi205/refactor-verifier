from hypothesis import strategies as st

# Each strategy yields a tuple of arguments for the function.
CASES = {
    "shipping_cost": st.tuples(st.integers(-1, 10), st.sampled_from(["IN", "US"]), st.booleans()),
}

