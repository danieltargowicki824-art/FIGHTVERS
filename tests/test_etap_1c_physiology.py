from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from apps.api.modules.auth.rate_limit import login_rate_limiter
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.physiology.models import FighterInjury
from apps.api.modules.physiology.service import (
    InsufficientStaminaError,
    OverlappingSessionError,
    RewardAlreadyClaimedError,
    SessionNotCompletedError,
    apply_stamina_regen,
    claim_training_session,
    get_or_create_physiology,
    rehab_injury,
    start_training_session,
)


def _seed_fighter(db_session_factory, ring_name: str = "PhysFighter") -> tuple[int, int]:
    from apps.api.modules.auth.models import Account, Player

    with db_session_factory() as db:
        player = Player()
        db.add(player)
        db.flush()
        acc = Account(
            player_id=player.id,
            username=f"u_{ring_name.lower()}",
            email=f"{ring_name.lower()}@example.com",
            password_hash="hashed",
        )
        db.add(acc)
        db.flush()
        fighter = Fighter(
            account_id=acc.id,
            ring_name=ring_name,
            gender="MALE",
            weight_class="M_MW",
            stance="ORTHODOX",
        )
        db.add(fighter)
        db.commit()
        return fighter.id, acc.id


def test_stamina_consumption_regen_and_independence(db_session_factory):
    fighter_id, acc_id = _seed_fighter(db_session_factory, "StaminaTest")
    t0 = datetime(2026, 12, 29, 0, 0, tzinfo=timezone.utc)

    with db_session_factory() as db:
        phys = get_or_create_physiology(db, fighter_id)
        phys.last_stamina_tick_at = t0
        db.commit()

        session = start_training_session(
            db, fighter_id, acc_id, "STRENGTH", idempotency_key="s1", now=t0
        )
        assert session.stamina_cost > 0
        phys_after_start = get_or_create_physiology(db, fighter_id)
        assert phys_after_start.stamina_current < 100.0
        assert phys_after_start.fatigue == 0.0  # fatigue rośnie dopiero po odbiorze treningu

        # Blokada kolidującej sesji
        with pytest.raises(OverlappingSessionError):
            start_training_session(
                db, fighter_id, acc_id, "TECHNICAL", idempotency_key="s2", now=t0 + timedelta(seconds=10)
            )

        # Przed końcem czasu nie można odebrać nagrody
        with pytest.raises(SessionNotCompletedError):
            claim_training_session(db, session.id, acc_id, now=t0 + timedelta(seconds=10))

        # Po zakończeniu odbiór nagrody + brak ponownego odbioru
        claimed = claim_training_session(db, session.id, acc_id, now=t0 + timedelta(seconds=120))
        assert claimed.status == "CLAIMED"
        phys_after_claim = get_or_create_physiology(db, fighter_id)
        assert phys_after_claim.fatigue > 0.0
        assert phys_after_claim.exp > 0

        with pytest.raises(RewardAlreadyClaimedError):
            claim_training_session(db, session.id, acc_id, now=t0 + timedelta(seconds=130))

        # Regeneracja staminy w czasie nie zeruje fatigue
        fatigue_before_regen = phys_after_claim.fatigue
        stamina_before_regen = phys_after_claim.stamina_current
        assert stamina_before_regen < 100.0
        regen_phys = apply_stamina_regen(db, fighter_id, now=t0 + timedelta(minutes=2, seconds=5))
        assert regen_phys.stamina_current > stamina_before_regen
        assert regen_phys.fatigue == fatigue_before_regen


def test_conditioning_growth_and_insufficient_stamina(db_session_factory):
    fighter_id, acc_id = _seed_fighter(db_session_factory, "CondTest")
    t0 = datetime(2026, 12, 29, 1, 0, tzinfo=timezone.utc)

    with db_session_factory() as db:
        phys = get_or_create_physiology(db, fighter_id)
        phys.last_stamina_tick_at = t0
        cond_before = phys.conditioning
        db.commit()

        s = start_training_session(db, fighter_id, acc_id, "CONDITIONING", idempotency_key="c1", now=t0)
        claim_training_session(db, s.id, acc_id, now=t0 + timedelta(minutes=5))
        phys_after = get_or_create_physiology(db, fighter_id)
        assert phys_after.conditioning > cond_before

        # Wyzerowanie staminy blokuje kolejny trening
        phys_after.stamina_current = 0.0
        db.commit()
        with pytest.raises(InsufficientStaminaError):
            start_training_session(db, fighter_id, acc_id, "SPARRING", idempotency_key="c2", now=t0 + timedelta(minutes=6))


def test_injury_escalation_and_rehab(db_session_factory):
    fighter_id, acc_id = _seed_fighter(db_session_factory, "InjTest")
    t0 = datetime(2026, 12, 29, 2, 0, tzinfo=timezone.utc)

    with db_session_factory() as db:
        inj = FighterInjury(
            fighter_id=fighter_id,
            body_part="HEAD",
            severity=1,
            status="ACTIVE",
            remaining_seconds=300,
        )
        db.add(inj)
        db.commit()
        db.refresh(inj)

        # Rehabilitacja zmniejsza pozostały czas i leczy kontuzję
        healed = rehab_injury(db, inj.id, acc_id, seconds=300, now=t0 + timedelta(minutes=5))
        assert healed.status == "HEALED"
        assert healed.remaining_seconds == 0


def test_physiology_api_smoke(api_client: TestClient):
    login_rate_limiter.reset()
    client = api_client
    player = client.post("/auth/players").json()
    acc = client.post(
        "/auth/accounts/register",
        json={
            "player_id": player["id"],
            "username": "phys_api",
            "email": "physapi@example.com",
            "password": "SecretPass123!",
        },
    ).json()
    token = client.post(
        "/auth/login",
        json={"identifier": "physapi@example.com", "password": "SecretPass123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    fighter = client.post(
        "/fighters",
        headers=headers,
        json={
            "account_id": acc["id"],
            "ring_name": "PhysApiChamp",
            "gender": "FEMALE",
            "weight_class": "W_FW",
        },
    ).json()

    resp = client.get(f"/physiology/{fighter['id']}")
    assert resp.status_code == 200
    assert resp.json()["stamina_max"] == 100.0
