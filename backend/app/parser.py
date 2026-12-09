import re
from dataclasses import dataclass
from decimal import Decimal

from .db import Product
from .matcher import identify
from .normalize import normalize

UNITS = {
    "bag": "bag bags mootai moottai மூட்டை மூட்டைகள் பை பைகள்",
    "rod": "rod rods குச்சி குச்சிகள்",
    "kg": "kg kgs kilo kilos கிலோ கிலோகிராம்",
    "load": "load loads லோடு",
    "piece": "piece pieces pcs nos துண்டு எண்ணிக்கை",
    "length": "length lengths நீளம்",
    "roll": "roll rolls ரோல்",
}
UNIT_MAP = {word: unit for unit, words in UNITS.items() for word in words.split()}
DELIVERY = {
    "today": "today",
    "இன்று": "today",
    "innaiku": "today",
    "tomorrow": "tomorrow",
    "நாளை": "tomorrow",
    "naalaiku": "tomorrow",
}
FILLER = {
    "please",
    "of",
    "need",
    "want",
    "send",
    "for",
    "venum",
    "vendum",
    "வேணும்",
    "வேண்டும்",
    "கொடுங்க",
}


@dataclass
class Parsed:
    source: str
    product: Product | None
    quantity: int
    unit: str
    delivery: str
    problem: str
    choices: list[str]


def parse(source: str, products: list[Product]) -> Parsed:
    value = normalize(source)
    # Protect grades and dimensions while finding the order quantity.
    protected: list[str] = []

    def protect(match: re.Match[str]) -> str:
        protected.append(match.group())
        return f" dimension{chr(97 + len(protected) - 1)} "

    value = re.sub(
        r"(?<!\S)(?:(?:opc|ஓபிசி)\s+\d+|\d+(?:\.\d+)?\s+(?:mm|inch))(?=\s|$)",
        protect,
        value,
    )
    words = value.split()
    quantities = [w for w in words if re.fullmatch(r"\d{1,7}(?:\.\d{1,3})?", w)]
    units = [UNIT_MAP[w] for w in words if w in UNIT_MAP]
    dates = [DELIVERY[w] for w in words if w in DELIVERY]
    name = " ".join(
        w
        for w in words
        if w not in quantities
        and w not in UNIT_MAP
        and w not in DELIVERY
        and w not in FILLER
    )
    for i, original in enumerate(protected):
        name = name.replace(f"dimension{chr(97 + i)}", original)
    product, choices = identify(name, products)
    quantity = int(Decimal(quantities[0]) * 1000) if len(quantities) == 1 else 0
    unit = units[0] if len(units) == 1 else ""
    problem = ""
    if product is None:
        problem = "Choose the exact product or grade."
    elif quantity <= 0:
        problem = "Give one positive quantity."
    elif unit != product.unit:
        problem = f"Specify the catalog unit: {product.unit}."
    elif quantity % product.step:
        problem = f"Order in steps of {product.step / 1000:g} {unit}."
    elif len(dates) > 1:
        problem = "Specify one delivery day."
    return Parsed(
        source,
        product,
        quantity,
        unit,
        dates[0] if len(dates) == 1 else "",
        problem,
        choices,
    )


def clauses(text: str) -> list[str]:
    return [
        line.strip()
        for line in re.split(
            r"[,;\n]+|\s+(?:and|plus|மற்றும்|மற்றும்ம்|matrum)\s+", text, flags=re.IGNORECASE
        )
        if line.strip()
    ]
