def dedupe(items):
    out = []
    for i in range(len(items)):
        found = False
        for j in range(len(out)):
            if out[j] == items[i]:
                found = True
        if found == False:
            out.append(items[i])
    return out
