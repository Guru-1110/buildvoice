from .db import Product
from .errors import DeskError
from .negotiate import offer
from .parser import clauses, parse
from .schemas import Line


def evaluate(text: str, products: list[Product], credit: int) -> list[Line]:
    parts = clauses(text)
    if not 1 <= len(parts) <= 12:
        raise DeskError(422, "line_count", "Enter between one and twelve order lines.")
    remaining = {p.sku: p.stock for p in products}
    lines = []
    for source in parts:
        item = parse(source, products)
        p = item.product
        line = Line(
            source=source,
            sku=p.sku if p else None,
            name=p.name if p else source,
            unit=p.unit if p else item.unit,
            requested=item.quantity / 1000,
            offered=0,
            price=p.price if p else 0,
            total=0,
            status="UNCLEAR",
            message=item.problem,
            choices=item.choices,
            delivery=item.delivery,
        )
        if p is not None and not item.problem:
            allowed = offer(item.quantity, remaining[p.sku], p.price, credit, p.step)
            reasons = []
            if item.quantity > remaining[p.sku]:
                reasons.append("stock")
            if item.quantity * p.price > credit * 1000:
                reasons.append("available credit")
            line.offered = allowed / 1000
            line.total = p.price * allowed // 1000
            line.status = "COUNTER" if reasons else "OK"
            line.message = (
                "Limited by " + " and ".join(reasons) + "." if reasons else "Ready"
            )
            remaining[p.sku] -= allowed
            credit -= line.total
        lines.append(line)
    return lines
