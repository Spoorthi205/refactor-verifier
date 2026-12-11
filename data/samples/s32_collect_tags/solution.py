def collect_tags(base, extra=None):
    out = []
    for t in base:
        if t not in out:
            out.append(t)
    if extra is not None:
        for t in extra:
            if t not in out:
                out.append(t)
    return out
