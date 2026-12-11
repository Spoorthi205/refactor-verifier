def flatten_once(items):
    out = []
    for item in items:
        if isinstance(item, (list, tuple)):
            for sub in item:
                out.append(sub)
        else:
            out.append(item)
    return out
