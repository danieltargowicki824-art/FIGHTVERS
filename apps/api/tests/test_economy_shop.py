from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from apps.api.db import Base, get_db
from apps.api.main import app


def _make_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "test_economy.sqlite"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def test_shop_items_catalog_available(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        res = client.get("/economy/shop/items")
        assert res.status_code == 200
        items = res.json()
        assert any(item["sku"] == "TONIC_SMALL" for item in items)
    finally:
        app.dependency_overrides.clear()


def test_shop_purchase_unknown_sku_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        res = client.post(
            "/economy/shop/purchase",
            json={"account_id": 999001, "sku": "NO_SUCH_ITEM", "quantity": 1},
        )
        assert res.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_shop_purchase_insufficient_balance_returns_409(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        res = client.post(
            "/economy/shop/purchase",
            json={
                "account_id": 999002,
                "sku": "RING_PASS",
                "quantity": 1,
                "idempotency_key": "test-shop-409-999002",
            },
        )
        assert res.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_shop_purchase_debit_and_idempotency(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        account_id = 999003

        credit_res = client.post(
            "/economy/transactions",
            json={
                "account_id": account_id,
                "amount": 500,
                "kind": "CREDIT",
                "tx_type": "CREDIT",
                "reference_key": "test-credit-999003",
            },
        )
        assert credit_res.status_code == 201

        idem_key = "test-shop-idem-999003"
        payload = {
            "account_id": account_id,
            "sku": "TONIC_SMALL",
            "quantity": 2,
            "idempotency_key": idem_key,
        }
        first = client.post("/economy/shop/purchase", json=payload)
        assert first.status_code == 201
        assert first.json()["total_cost"] == 200

        second = client.post("/economy/shop/purchase", json=payload)
        assert second.status_code == 201
        assert second.json()["transaction"]["id"] == first.json()["transaction"]["id"]

        wallet = client.get(f"/economy/wallets/{account_id}")
        assert wallet.status_code == 200
        assert wallet.json()["balance"] == 300
    finally:
        app.dependency_overrides.clear()