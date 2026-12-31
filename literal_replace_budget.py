"""Reference for nonempty ASCII literal replacement with an explicit count budget."""

def replace_literal(text, pattern, replacement, count, case=True):
    if text is not None and (type(text) is not str or not text.isascii()):
        raise ValueError("expected ASCII string or null")
    if (type(pattern) is not str or not pattern or not pattern.isascii()
            or type(replacement) is not str or not replacement.isascii()
            or type(count) is not int or count < -1 or type(case) is not bool):
        raise ValueError("invalid literal replacement policy")
    if text is None or count == 0:
        return text
    source = text if case else text.lower()
    needle = pattern if case else pattern.lower()
    cursor = 0
    result = []
    while count != 0:
        at = source.find(needle,cursor)
        if at < 0:
            break
        result.extend((text[cursor:at],replacement))
        cursor = at + len(pattern)
        if count > 0:
            count -= 1
    result.append(text[cursor:])
    return "".join(result)
