def compress_runs(text):
    if text == "":
        return ""
    parts = []
    current = text[0]
    count = 1
    for i in range(1, len(text)):
        if text[i] == current:
            count = count + 1
        else:
            parts.append(current + str(count))
            current = text[i]
            count = 1
    parts.append(current + str(count))
    return "".join(parts)
