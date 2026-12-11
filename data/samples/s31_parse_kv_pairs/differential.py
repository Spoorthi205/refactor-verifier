from hypothesis import strategies as st

CASES = {
    "parse_kv": st.tuples(st.one_of(st.none(), st.text(alphabet="ab=12; ", max_size=20))),
}
