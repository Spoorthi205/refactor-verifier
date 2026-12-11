from solution import top_scores

def test_caller_list_untouched_and_ties_kept():
    scores = [4, 9, 4, 2]
    assert top_scores(scores, 3) == [9, 4, 4]
    assert scores == [4, 9, 4, 2]
