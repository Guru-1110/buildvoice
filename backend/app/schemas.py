from typing import Literal

from pydantic import BaseModel, Field


class Draft(BaseModel):
    customer_id: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=1000)


class Ticket(BaseModel):
    token: str = Field(min_length=1, max_length=16000)


class Line(BaseModel):
    source: str
    sku: str | None
    name: str
    unit: str
    requested: float
    offered: float
    price: int
    total: int
    status: Literal["OK", "UNCLEAR", "COUNTER"]
    message: str
    choices: list[str]
    delivery: str


class Preview(BaseModel):
    transcript: str
    lines: list[Line]
    total: int
    reply: str
    token: str
    confirmable: bool


class Receipt(BaseModel):
    id: str
    total: int


class StockItem(BaseModel):
    sku: str
    name: str
    tamil: str
    category: str
    unit: str
    price: int
    stock: float


class Account(BaseModel):
    id: int
    name: str
    available: int


class Inventory(BaseModel):
    products: list[StockItem]
    customers: list[Account]


class Health(BaseModel):
    status: str
    speech: Literal["live", "replay", "unavailable"]
    examples: list[str]


class Transcript(BaseModel):
    text: str
    mode: Literal["live", "replay"]
