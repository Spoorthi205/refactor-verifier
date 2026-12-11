def is_valid_pin(pin):
    if pin is None:
        return False
    if type(pin) != str:
        return False
    if len(pin) != 4 and len(pin) != 6:
        return False
    for ch in pin:
        if not ch.isdigit():
            return False
    all_same = True
    for ch in pin:
        if ch != pin[0]:
            all_same = False
    if all_same:
        return False
    return True
