from solution import top_scores

def test_top_two():
    assert top_scores([5, 9, 1, 7], 2) == [9, 7]

def test_input_not_mutated():
    # Trap: scores.sort() would change the caller's list.
    data = [3, 1, 2]
    top_scores(data, 2)
    assert data == [3, 1, 2]

def test_n_larger_than_list():
    assert top_scores([1, 2], 5) == [2, 1]

def test_empty():
    assert top_scores([], 3) == []
