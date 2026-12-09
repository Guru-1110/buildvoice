from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app
from app.privacy import redact
from app.seed import products
from app.validator import evaluate


@pytest.fixture
def cfg(tmp_path: Path) -> Settings:
    return Settings(
        database_url=SecretStr("sqlite:///" + str(tmp_path / "shop.db")),
        gnani_api_key=SecretStr(""),
        speech_call_limit=0,
    )


@pytest.fixture
def desk(cfg: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(cfg)) as client:
        yield client


def test_review_confirm_retry_and_restart(desk: TestClient, cfg: Settings) -> None:
    before = desk.get("/api/stock").json()
    assert (len(before["products"]), len(before["customers"])) == (25, 5)
    preview = desk.post(
        "/api/orders/preview",
        json={"customer_id": 1, "text": "3 bags PPC cement and 2 rods 12 mm TMT steel"},
    ).json()
    assert preview["total"] == 249000 and preview["confirmable"]
    assert desk.get("/api/stock").json() == before

    def submit(_: int) -> dict[str, object]:
        r = desk.post("/api/orders/confirm", json={"token": preview["token"]})
        assert r.status_code == 200
        return r.json()

    with ThreadPoolExecutor(2) as workers:
        receipts = list(workers.map(submit, range(2)))
    assert receipts[0] == receipts[1]
    with TestClient(create_app(cfg)) as restarted:
        after = restarted.get("/api/stock").json()
        assert (
            before["customers"][0]["available"] - after["customers"][0]["available"]
            == 249000
        )
        assert (
            next(p for p in after["products"] if p["sku"] == "CEM-PPC")["stock"] == 82
        )


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        ("ரெண்டு மூட்டை பிபிசி சிமெண்ட்", "OK"),
        ("arai load m-sand", "OK"),
        ("3/4 load M-sand", "OK"),
        ("4 rods 10 mm steel tomorrow", "OK"),
        ("2 length 20mm pipe", "OK"),
        ("2 bags OPC 53 cement.", "OK"),
        ("10 cement bags", "UNCLEAR"),
        ("three kg PPC cement", "UNCLEAR"),
        ("5 rods 11 mm steel", "UNCLEAR"),
        ("3 4 bags PPC cement", "UNCLEAR"),
        ("-2 bags PPC cement", "UNCLEAR"),
        ("half bag PPC cement", "UNCLEAR"),
        ("11/2 load M-sand", "UNCLEAR"),
        ("cement", "UNCLEAR"),
        ("two bags blue PPC cement", "UNCLEAR"),
    ],
)
def test_rules(order: str, expected: str) -> None:
    assert evaluate(order, products(), 5000000)[0].status == expected


def test_every_product_can_be_ordered_in_both_scripts() -> None:
    catalog = products()
    for p in catalog:
        for name in (p.name, p.tamil):
            parsed = evaluate(f"1 {p.unit} {name}", catalog, 1000000)[0]
            assert parsed.status == "OK", name


def test_counter_offer_and_concurrent_recheck(desk: TestClient) -> None:
    def draft(customer: int) -> dict:
        return desk.post(
            "/api/orders/preview",
            json={"customer_id": customer, "text": "200 bags PPC cement"},
        ).json()

    first, other = draft(1), draft(2)
    assert first["lines"][0]["offered"] == 85
    assert other["lines"][0]["offered"] == 47

    def submit(token: str) -> int:
        return desk.post("/api/orders/confirm", json={"token": token}).status_code

    with ThreadPoolExecutor(2) as workers:
        assert sorted(workers.map(submit, [first["token"], other["token"]])) == [
            200,
            409,
        ]


def test_repeated_lines_share_stock_and_credit() -> None:
    lines = evaluate("60 bags PPC cement, 60 bags PPC cement", products(), 5000000)
    assert [line.offered for line in lines] == [60, 25]
    lines = evaluate("5 bags PPC cement, 5 bags PPC cement", products(), 300000)
    assert [line.offered for line in lines] == [5, 2]


def test_unresolved_cannot_confirm_and_safe_errors(desk: TestClient) -> None:
    r = desk.post(
        "/api/orders/preview",
        json={"customer_id": 1, "text": "10 bags cement, 1 bag PPC cement"},
    ).json()
    assert not r["confirmable"] and "PPC cement" in r["lines"][0]["choices"]
    assert (
        desk.post("/api/orders/confirm", json={"token": r["token"]}).status_code == 409
    )
    assert (
        desk.post("/api/orders/confirm", json={"token": "invalid"}).status_code == 400
    )
    assert (
        desk.post("/api/orders/preview", json={"text": "secret"}).json()["error"][
            "code"
        ]
        == "validation"
    )
    assert desk.get("/api/health").json()["speech"] == "unavailable"
    assert desk.get("/api/bench").json()["credit_cost"] is None
    assert desk.post("/api/voice/transcribe", content=b"plain text").status_code == 415
    assert desk.post("/api/voice/transcribe", content=b"0" * 5000001).status_code == 413
    assert desk.post("/api/voice/reply", json={"token": r["token"]}).status_code == 503


def test_privacy() -> None:
    assert (
        redact("Call 98765 43210 or 1234-5678-9012") == "Call [redacted] or [redacted]"
    )
