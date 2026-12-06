def is_valid_email(s):
    if s is None:
        return False
    if type(s) != str:
        return False
    if s.count("@") != 1:
        return False
    parts = s.split("@")
    name = parts[0]
    domain = parts[1]
    if len(name) == 0:
        return False
    if "." not in domain:
        return False
    if domain.startswith(".") or domain.endswith("."):
        return False
    if " " in s:
        return False
    return True
