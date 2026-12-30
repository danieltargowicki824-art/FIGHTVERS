import json

from fastapi.testclient import TestClient

from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.settlement import settle_fight
from apps.api.modules.physiology.models import FighterPhysiology


def test_fight_report_http_contract_after_settlement(api_client: TestClient, db_session_factory) -> None:
    with db_session_factory() as db:
        fa = Fighter(
            account_id=101,
            ring_name="ReportAlpha",
            gender="MALE",
            weight_class="M_MW",
            stance="ORTHODOX",
            wins=0,
            losses=0,
            draws=0,
        )
        fb = Fighter(
            account_id=102,
            ring_name="ReportBeta",
            gender="MALE",
            weight_class="M_MW",
            stance="SOUTHPAW",
            wins=0,
            losses=0,
            draws=0,
        )
        db.add_all([fa, fb])
        db.flush()

        db.add_all(
            [
                FighterPhysiology(fighter_id=fa.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
                FighterPhysiology(fighter_id=fb.id, stamina_current=100.0, stamina_max=100.0, fatigue=0.0, conditioning=60.0, exp=0),
            ]
        )
        db.commit()

        fight = settle_fight(
            db,
            fighter_a_id=fa.id,
            fighter_b_id=fb.id,
            seed=99,
            rounds=3,
            challenge_id=9201,
            commit=True,
        )
        fight_id = fight.id
        fa_id, fb_id = fa.id, fb.id

    resp = api_client.get(f"/fights/{fight_id}")
    assert resp.status_code == 200, resp.text
    payload = resp.json()

    assert payload["id"] == fight_id
    assert isinstance(payload.get("summary_log"), str) and payload["summary_log"]

    summary = json.loads(payload["summary_log"])
    deltas = summary.get("physiology_deltas") or {}
    assert str(fa_id) in deltas
    assert str(fb_id) in deltas