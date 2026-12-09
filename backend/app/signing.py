import base64
import hashlib
import hmac
import time
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from .errors import DeskError
from .schemas import Line


class QuotedItem(BaseModel):
    sku: str
    amount: int
    price: int
    delivery: str


class Quote(BaseModel):
    id: str
    customer: int
    expiry: int
    items: list[QuotedItem]
    confirmable: bool
    reply: str


def sign(
    key: str, customer: int, lines: list[Line], reply: str, confirmable: bool
) -> str:
    quote = Quote(
        id=str(uuid4()),
        customer=customer,
        expiry=int(time.time()) + 900,
        confirmable=confirmable,
        reply=reply,
        items=[
            QuotedItem(
                sku=line.sku,
                amount=round(line.offered * 1000),
                price=line.price,
                delivery=line.delivery,
            )
            for line in lines
            if line.sku and line.offered
        ],
    )
    payload = base64.urlsafe_b64encode(quote.model_dump_json().encode()).rstrip(b"=")
    signature = hmac.new(key.encode(), payload, hashlib.sha256).hexdigest()
    return payload.decode() + "." + signature


def verify(token: str, key: str) -> Quote:
    payload, _, signature = token.partition(".")
    if (
        not payload.isascii()
        or not signature.isascii()
        or not hmac.compare_digest(
            signature,
            hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest(),
        )
    ):
        raise DeskError(400, "invalid_quote", "Review the order again.")
    try:
        return Quote.model_validate_json(base64.urlsafe_b64decode(payload + "==="))
    except (ValueError, ValidationError) as error:
        raise DeskError(400, "invalid_quote", "Review the order again.") from error


def current(quote: Quote) -> None:
    if quote.expiry < time.time():
        raise DeskError(
            409,
            "expired",
            "This review expired. Review the current stock and prices again.",
        )
