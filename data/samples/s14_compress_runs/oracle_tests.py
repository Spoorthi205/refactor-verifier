from solution import compress_runs

def test_consecutive_only_not_global_counts():
    # Trap: Counter or sorting breaks repeated non-adjacent characters.
    assert compress_runs("ababa") == "a1b1a1b1a1"
    assert compress_runs("aabbbaa") == "a2b3a2"
