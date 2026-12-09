from fastapi import APIRouter, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import Customer, DeskState, Order, Product, transaction
from ..errors import DeskError
from ..privacy import redact
from ..reply import compose
from ..schemas import Draft, Preview, Receipt, Ticket
from ..signing import current, sign, verify
from ..validator import evaluate

router = APIRouter(prefix="/api/orders")


def key(session: Session) -> str:
    return session.scalars(select(DeskState.signing_key).where(DeskState.id == 1)).one()


@router.post("/preview")
def preview(draft: Draft, request: Request) -> Preview:
    transcript = redact(draft.text.strip())
    with transaction(request.app.state.engine) as session:
        customer = session.get(Customer, draft.customer_id)
        if customer is None:
            raise DeskError(404, "customer", "Choose a sample customer.")
        products = list(session.scalars(select(Product)))
        lines = evaluate(transcript, products, customer.available)
        total = sum(line.total for line in lines)
        ready = total > 0 and all(line.status != "UNCLEAR" for line in lines)
        reply = compose(lines, products)
        return Preview(
            transcript=transcript,
            lines=lines,
            total=total,
            reply=reply,
            token=sign(key(session), customer.id, lines, reply, ready),
            confirmable=ready,
        )


@router.post("/confirm")
def confirm(ticket: Ticket, request: Request) -> Receipt:
    with transaction(request.app.state.engine, write=True) as session:
        quote = verify(ticket.token, key(session))
        # Lock the customer before checking the receipt so retries see the committed order.
        customer = session.scalars(
            select(Customer).where(Customer.id == quote.customer).with_for_update()
        ).one()
        previous = session.get(Order, quote.id)
        if previous:
            return Receipt(id=previous.id, total=previous.total)
        current(quote)
        if not quote.confirmable or not quote.items:
            raise DeskError(409, "unclear", "Resolve the order before confirming.")
        ids = sorted({item.sku for item in quote.items})
        locked = {
            p.sku: p
            for p in session.scalars(
                select(Product)
                .where(Product.sku.in_(ids))
                .order_by(Product.sku)
                .with_for_update()
            )
        }
        total = 0
        for item in quote.items:
            product = locked.get(item.sku)
            if (
                product is None
                or product.stock < item.amount
                or product.price != item.price
            ):
                raise DeskError(
                    409, "stock_changed", "Inventory changed. Review the order again."
                )
            product.stock -= item.amount
            total += product.price * item.amount // 1000
        if customer.available < total:
            raise DeskError(
                409,
                "credit_changed",
                "Available credit changed. Review the order again.",
            )
        customer.available -= total
        session.add(
            Order(
                id=quote.id,
                customer_id=customer.id,
                total=total,
                items=[item.model_dump() for item in quote.items],
            )
        )
        return Receipt(id=quote.id, total=total)
