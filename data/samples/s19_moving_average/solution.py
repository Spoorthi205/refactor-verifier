def moving_average(numbers, k):
    if k <= 0:
        raise ValueError("k must be positive")
    if len(numbers) < k:
        return []
    out = []
    for i in range(len(numbers) - k + 1):
        total = 0
        for j in range(k):
            total = total + numbers[i + j]
        out.append(round(total / k, 2))
    return out
