from hypothesis import strategies as st

CASES = {
    "ticket_price": st.tuples(st.integers(-2, 90), st.booleans(), st.booleans()),
}
