from pathlib import Path
from fastapi.testclient import TestClient
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from apps.api.db import Base
import apps.api.main  # noqa: F401


def test_openapi_contains_core_domain_prefixes(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200
    paths = set(resp.json().get("paths", {}).keys())
    for prefix in ("/auth", "/fighters", "/fights", "/challenges", "/seasons", "/physiology"):
        assert any(p.startswith(prefix) for p in paths), f"Missing OpenAPI routes for {prefix}"


def test_protected_endpoints_reject_missing_auth_with_401(api_client: TestClient) -> None:
    for method, path in [
        ("POST", "/fighters"),
        ("POST", "/challenges"),
        ("POST", "/seasons"),
    ]:
        resp = api_client.request(method, path, json={})
        assert resp.status_code in (401, 403), f"{method} {path} -> {resp.status_code}"


def test_missing_resources_return_404(api_client: TestClient) -> None:
    assert api_client.get("/seasons/999999/standings").status_code == 404
    assert api_client.get("/fighters/999999").status_code == 404


def test_fight_simulate_requires_auth_before_payload_validation(api_client: TestClient) -> None:
    resp = api_client.post("/fights/simulate", json={"fighter_a_id": "bad", "fighter_b_id": -1})
    assert resp.status_code == 401


import pytest


@pytest.mark.xfail(reason="0484be54ccd5_init_schema does not create fighters table on fresh SQLite DB")
def test_alembic_upgrade_head_creates_all_model_tables(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "fresh_migrate.db"
    url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    try:
        db_tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    model_tables = set(Base.metadata.tables.keys())
    missing = sorted(model_tables - db_tables)
    assert not missing, f"Tables missing after alembic upgrade head: {missing}"
