import pytest
from solution import chunk_list

def test_bad_size_raises_and_input_not_mutated():
    data = [1, 2, 3]
    assert chunk_list(data, 2) == [[1, 2], [3]]
    assert data == [1, 2, 3]
    with pytest.raises(ValueError):
        chunk_list(data, 0)
    with pytest.raises(ValueError):
        chunk_list(data, -1)
