def normalize_name(name):
    if name is None:
        return None
    parts = name.strip().split()
    out = []
    for p in parts:
        out.append(p[0].upper() + p[1:].lower())
    return " ".join(out)
