def safe_get(data, keys, default=None):
    current = data
    for key in keys:
        if current is None or type(current) != dict:
            return default
        if key not in current:
            return default
        current = current[key]
    return current
