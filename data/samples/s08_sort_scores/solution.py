def top_scores(scores, n):
    copy = []
    for s in scores:
        copy.append(s)
    for i in range(len(copy)):
        for j in range(len(copy) - 1 - i):
            if copy[j] < copy[j + 1]:
                t = copy[j]
                copy[j] = copy[j + 1]
                copy[j + 1] = t
    return copy[:n]
