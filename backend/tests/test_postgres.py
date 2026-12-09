import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.engine import make_url

from app.config import Settings
from app.main import create_app


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_URL"),
    reason="requires the isolated PostgreSQL CI service",
)
def test_postgres_concurrent_order() -> None:
    url = os.environ["TEST_POSTGRES_URL"]
    assert make_url(url).database == "buildvoice_test"
    with TestClient(create_app(Settings(database_url=SecretStr(url)))) as client:
        before = client.get("/api/stock").json()["customers"][0]["available"]
        quote = client.post(
            "/api/orders/preview", json={"text": "1 bag PPC cement", "customer_id": 1}
        ).json()

        def confirm(_: int) -> str:
            return client.post(
                "/api/orders/confirm", json={"token": quote["token"]}
            ).json()["id"]

        with ThreadPoolExecutor(2) as workers:
            assert len(set(workers.map(confirm, range(2)))) == 1
        assert (
            client.get("/api/stock").json()["customers"][0]["available"]
            == before - 38000
        )
