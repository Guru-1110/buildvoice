import re
import unicodedata

GROUPS = {
    "0": "zero பூஜ்ஜியம்",
    "1": "one oru onnu ondru ஒரு ஒன்று",
    "2": "two rendu irandu இரண்டு ரெண்டு",
    "3": "three moonu moondru மூன்று மூணு",
    "4": "four naalu நான்கு நாலு",
    "5": "five anju ainthu ஐந்து அஞ்சு",
    "6": "six aaru ஆறு",
    "7": "seven ezhu ஏழு",
    "8": "eight ettu எட்டு",
    "9": "nine onbathu ஒன்பது",
    "10": "ten pathu patthu பத்து",
    "15": "fifteen pathinainthu பதினைந்து",
    "20": "twenty irubathu இருபது",
    "30": "thirty muppathu முப்பது",
    "50": "fifty ambathu ஐம்பது",
    "100": "hundred nooru நூறு",
    "0.5": "half arai அரை",
    "0.25": "quarter kaal கால்",
    "0.75": "mukkaal முக்கால்",
}
WORDS = {v: k for k, group in GROUPS.items() for v in group.split()}


def normalize(value: str) -> str:
    value = value.replace("½", " 0.5 ").replace("¼", " 0.25 ").replace("¾", " 0.75 ")
    value = unicodedata.normalize("NFKC", value).casefold().strip()
    value = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", value)
    value = re.sub(r"(\d)\s*(?:மிமீ|mm)(?![a-z])", r"\1 mm ", value)
    value = value.replace("அங்குல", "inch").rstrip(".!?। ")
    value = re.sub(
        r"(?<!\S)(1/2|1/4|3/4)(?!\S)",
        lambda m: {"1/2": "0.5", "1/4": "0.25", "3/4": "0.75"}[m.group()],
        value,
    )
    value = " ".join(WORDS.get(word, word) for word in value.split())
    return value
