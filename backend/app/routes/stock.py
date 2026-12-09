from fastapi import APIRouter, Request
from sqlalchemy import select

from ..db import Customer, Product, transaction
from ..schemas import Account, Inventory, StockItem

router = APIRouter()


@router.get("/api/stock")
def inventory(request: Request) -> Inventory:
    with transaction(request.app.state.engine) as session:
        return Inventory(
            products=[
                StockItem(
                    sku=p.sku,
                    name=p.name,
                    tamil=p.tamil,
                    price=p.price,
                    category=p.category,
                    unit=p.unit,
                    stock=p.stock / 1000,
                )
                for p in session.scalars(select(Product).order_by(Product.sku))
            ],
            customers=[
                Account(id=c.id, name=c.name, available=c.available)
                for c in session.scalars(select(Customer).order_by(Customer.id))
            ],
        )
