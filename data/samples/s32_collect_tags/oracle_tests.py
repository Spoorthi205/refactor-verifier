from solution import collect_tags

def test_no_mutation_and_no_mutable_default_leak():
    base = ["x"]
    first = collect_tags(base)
    first.append("mutated")
    second = collect_tags(base)
    assert second == ["x"]
    assert base == ["x"]
