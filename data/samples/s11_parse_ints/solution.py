def parse_ints(text):
    result = []
    if text is None:
        return result
    for piece in text.split(","):
        piece = piece.strip()
        try:
            value = int(piece)
            result.append(value)
        except ValueError:
            pass
    return result
