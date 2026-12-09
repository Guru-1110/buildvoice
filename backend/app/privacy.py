import re
import unicodedata


def redact(text: str) -> str:
    digits = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
    pattern = (
        r"(?<!\d)(?:\d{4}[ -]?\d{4}[ -]?\d{4}|(?:\+91[ -]?)?\d{5}[ -]?\d{5})(?!\d)"
    )
    return re.sub(pattern, "[redacted]", digits)
