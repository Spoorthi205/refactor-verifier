def slugify(text):
    if text is None:
        return ""
    cleaned = []
    prev_dash = False
    for ch in text.strip().lower():
        if ch.isalnum():
            cleaned.append(ch)
            prev_dash = False
        else:
            if not prev_dash and len(cleaned) > 0:
                cleaned.append("-")
                prev_dash = True
    while len(cleaned) > 0 and cleaned[-1] == "-":
        cleaned.pop()
    return "".join(cleaned)
