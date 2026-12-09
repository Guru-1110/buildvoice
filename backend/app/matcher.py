from rapidfuzz import fuzz

from .db import Product
from .normalize import normalize


def identify(term: str, products: list[Product]) -> tuple[Product | None, list[str]]:
    tokens = set(term.split())
    ranked: list[tuple[float, str]] = []
    exact: list[Product] = []
    for product in products:
        names = {normalize(alias) for alias in product.aliases}
        if term in names:
            exact.append(product)
        score = max(
            (
                max(
                    fuzz.ratio(term, name),
                    95 if tokens and tokens <= set(name.split()) else 0,
                )
                for name in names
            ),
            default=0,
        )
        ranked.append((score, product.name))
    if len(exact) == 1:
        return exact[0], []
    # Suggestions may be fuzzy. Only an exact catalog alias can authorize a sale.
    return None, [name for score, name in sorted(ranked, reverse=True) if score >= 60][
        :5
    ]
