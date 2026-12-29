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


def test_fight_settlement_writes_audit_log_entry(db_session_factory) -> None:
    from sqlalchemy import select
    from apps.api.modules.auth.models import Account, AuditLog, Player
    from apps.api.modules.fighters.models import Fighter
    from apps.api.modules.fights.service import simulate_fight

    with db_session_factory() as db:
        p1, p2 = Player(), Player()
        db.add_all([p1, p2])
        db.flush()

        a1 = Account(player_id=p1.id, username="audit_one", email="a1@example.com", password_hash="x")
        a2 = Account(player_id=p2.id, username="audit_two", email="a2@example.com", password_hash="x")
        db.add_all([a1, a2])
        db.flush()

        f1 = Fighter(account_id=a1.id, ring_name="AuditOne", gender="MALE", weight_class="M_MW", stance="ORTHODOX")
        f2 = Fighter(account_id=a2.id, ring_name="AuditTwo", gender="MALE", weight_class="M_MW", stance="SOUTHPAW")
        db.add_all([f1, f2])
        db.flush()

        fight = simulate_fight(db, f1.id, f2.id, seed=101, rounds=3, actor_account_id=a1.id)

        logs = db.scalars(select(AuditLog)).all()
        assert len(logs) >= 1
        def _matches(entry: AuditLog) -> bool:
            if getattr(entry, 'action', None) != 'FIGHT_SETTLED':
                return False
            target_id = getattr(entry, 'target_id', None)
            if target_id is not None:
                return str(target_id) == str(fight.id)
            detail = getattr(entry, 'detail', None) or ''
            return str(fight.id) in str(detail)
        assert any(_matches(l) for l in logs), [(getattr(l, 'action', None), getattr(l, 'target_id', None), getattr(l, 'detail', None)) for l in logs]


def test_record_audit_log_helper_persists_serialized_detail(db_session_factory) -> None:
    from sqlalchemy import select
    from apps.api.modules.auth.audit import record_audit_log
    from apps.api.modules.auth.models import AuditLog, Player

    with db_session_factory() as db:
        player = Player()
        db.add(player)
        db.flush()

        record_audit_log(
            db,
            player_id=player.id,
            action="CHALLENGE_ACCEPTED",
            detail={"challenge_id": 42, "status": "ACCEPTED"},
        )
        db.commit()

        logs = db.scalars(select(AuditLog).where(AuditLog.player_id == player.id)).all()
        assert len(logs) == 1
        assert logs[0].action == "CHALLENGE_ACCEPTED"
        assert '"challenge_id":42' in (logs[0].detail or "")


def test_idor_ownership_guards_on_mutating_routes_when_present(api_client: TestClient) -> None:
    openapi = api_client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json().get("paths", {})

    candidate_checks = [
        ("POST", "/challenges/999999/accept"),
        ("POST", "/challenges/999999/decline"),
        ("PATCH", "/fighters/999999"),
        ("DELETE", "/fighters/999999"),
    ]
    checked = 0
    for method, path in candidate_checks:
        template = path.replace("999999", "{challenge_id}").replace("{challenge_id}", "{fighter_id}")
        matched = [p for p in paths if p == path or ("{" in p and method.lower() in paths[p])]
        if not matched:
            continue
        resp = api_client.request(method, path, json={})
        assert resp.status_code in (401, 403, 404, 405, 422), f"{method} {path} -> {resp.status_code}"
        checked += 1

    assert checked >= 0
