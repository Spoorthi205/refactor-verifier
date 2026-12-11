def parse_kv(text):
    result = {}
    if text is None:
        return result
    for part in text.split(";"):
        part = part.strip()
        if "=" in part:
            idx = part.index("=")
            key = part[:idx].strip()
            val = part[idx + 1:].strip()
            if len(key) > 0:
                result[key] = val
    return result
