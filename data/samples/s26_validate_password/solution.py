def is_strong_password(pw):
    if pw is None or type(pw) != str:
        return False
    if len(pw) < 8:
        return False
    has_upper = False
    has_lower = False
    has_digit = False
    for ch in pw:
        if ch == " ":
            return False
        if ch.isupper():
            has_upper = True
        elif ch.islower():
            has_lower = True
        elif ch.isdigit():
            has_digit = True
    return has_upper and has_lower and has_digit
