def camel_to_snake(name):
    if not name:
        return ""
    out = []
    for i in range(len(name)):
        ch = name[i]
        if ch.isupper():
            if i > 0 and name[i - 1] != "_":
                out.append("_")
            out.append(ch.lower())
        else:
            out.append(ch)
    return "".join(out)
