def chunk_list(items, size):
    if size <= 0:
        raise ValueError("size must be positive")
    chunks = []
    current = []
    for x in items:
        current.append(x)
        if len(current) == size:
            chunks.append(current)
            current = []
    if len(current) > 0:
        chunks.append(current)
    return chunks
