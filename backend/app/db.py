from collections.abc import Iterator
from contextlib import contextmanager
from secrets import token_hex

from sqlalchemy import JSON, String, create_engine, event, select, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    sku: Mapped[str] = mapped_column(String(24), primary_key=True)
    name: Mapped[str]
    tamil: Mapped[str]
    category: Mapped[str]
    unit: Mapped[str]
    price: Mapped[int]  # paise per catalog unit
    stock: Mapped[int]  # thousandths of catalog units
    step: Mapped[int]
    aliases: Mapped[list[str]] = mapped_column(JSON)


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    available: Mapped[int]  # paise of remaining demo credit


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    customer_id: Mapped[int]
    total: Mapped[int]
    items: Mapped[list[dict[str, object]]] = mapped_column(JSON)


class DeskState(Base):
    __tablename__ = "desk_state"
    id: Mapped[int] = mapped_column(primary_key=True)
    signing_key: Mapped[str]
    speech_calls: Mapped[int]


def connect(url: str) -> Engine:
    target = make_url(url)
    if target.drivername in ("postgresql", "postgres"):
        target = target.set(drivername="postgresql+psycopg")
    engine = create_engine(target, pool_pre_ping=True, hide_parameters=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def sqlite_options(connection, _record) -> None:  # type: ignore[no-untyped-def]
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=10000")

    return engine


@contextmanager
def transaction(engine: Engine, write: bool = False) -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session, session.begin():
        if write and engine.dialect.name == "sqlite":
            session.execute(text("BEGIN IMMEDIATE"))
        yield session


def initialize(engine: Engine) -> None:
    from .seed import customers, products

    Base.metadata.create_all(engine)
    with transaction(engine, write=True) as session:
        if engine.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(804015)"))
        if session.get(DeskState, 1) is None:
            session.add(DeskState(id=1, signing_key=token_hex(32), speech_calls=0))
        existing = set(session.scalars(select(Product.sku)))
        session.add_all(row for row in products() if row.sku not in existing)
        session.add_all(
            row for row in customers() if session.get(Customer, row.id) is None
        )
