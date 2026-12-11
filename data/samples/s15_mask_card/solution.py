def mask_card(number):
    if number is None:
        return None
    digits = []
    for ch in number:
        if ch.isdigit():
            digits.append(ch)
    if len(digits) <= 4:
        return number
    to_mask = len(digits) - 4
    masked_count = 0
    out = []
    for ch in number:
        if ch.isdigit() and masked_count < to_mask:
            out.append("*")
            masked_count = masked_count + 1
        else:
            out.append(ch)
    return "".join(out)
