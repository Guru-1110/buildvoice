from .db import Product
from .schemas import Line

SMALL = [
    "பூஜ்ஜியம்",
    "ஒன்று",
    "இரண்டு",
    "மூன்று",
    "நான்கு",
    "ஐந்து",
    "ஆறு",
    "ஏழு",
    "எட்டு",
    "ஒன்பது",
    "பத்து",
]
UNITS = {
    "bag": "மூட்டை",
    "rod": "கம்பி",
    "kg": "கிலோ",
    "load": "லோடு",
    "piece": "எண்ணிக்கை",
    "length": "நீளம்",
    "roll": "ரோல்",
}


def number(value: float) -> str:
    if value.is_integer() and 0 <= value < len(SMALL):
        return SMALL[int(value)]
    return f"{value:g}"


def compose(lines: list[Line], catalog: list[Product]) -> str:
    names = {p.sku: p.tamil for p in catalog}
    phrases = []
    for line in lines:
        if line.status == "UNCLEAR":
            phrases.append("பொருள், அளவு, அலகு ஆகியவற்றைத் தெளிவாகக் குறிப்பிடுங்கள்.")
        else:
            description = (
                f"{names[line.sku or '']} {number(line.offered)} {UNITS[line.unit]}"
            )
            if line.status == "COUNTER":
                reason = "கையிருப்பு" if "stock" in line.message else ""
                if "credit" in line.message:
                    reason = (reason + " மற்றும் " if reason else "") + "கடன் வரம்பு"
                phrases.append(f"{reason} காரணமாக {description} மட்டுமே வழங்க முடியும்.")
            else:
                phrases.append(f"{description} வழங்க முடியும்.")
    if all(line.status != "UNCLEAR" for line in lines) and any(
        line.total for line in lines
    ):
        phrases.append("இந்த ஆர்டரை உறுதிப்படுத்துகிறீர்களா?")
    return " ".join(phrases)
