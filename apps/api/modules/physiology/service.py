from datetime import datetime, timedelta, timezone
import hashlib
from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.modules.auth.models import Account
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.physiology.models import (
    BODY_PARTS,
    TRAINING_PROFILES,
    FighterInjury,
    FighterPhysiology,
    TrainingSession,
)


class PhysiologyError(Exception):
    pass


class FighterNotFoundError(PhysiologyError):
    pass


class ForbiddenFighterError(PhysiologyError):
    pass


class InvalidTrainingTypeError(PhysiologyError):
    pass


class OverlappingSessionError(PhysiologyError):
    pass


class InsufficientStaminaError(PhysiologyError):
    pass


class SessionNotFoundError(PhysiologyError):
    pass


class RewardAlreadyClaimedError(PhysiologyError):
    pass


class SessionNotCompletedError(PhysiologyError):
    pass


class InjuryNotFoundError(PhysiologyError):
    pass


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_or_create_physiology(db: Session, fighter_id: int) -> FighterPhysiology:
    fighter = db.get(Fighter, fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    phys = db.get(FighterPhysiology, fighter_id)
    if phys is None:
        phys = FighterPhysiology(fighter_id=fighter_id)
        db.add(phys)
        db.flush()
    return phys


def apply_stamina_regen(
    db: Session,
    fighter_id: int,
    *,
    now: datetime | None = None,
    regen_per_minute: float = 10.0,
) -> FighterPhysiology:
    current_time = _ensure_utc(now or datetime.now(timezone.utc))
    phys = get_or_create_physiology(db, fighter_id)
    last_tick = _ensure_utc(phys.last_stamina_tick_at)
    elapsed_seconds = max(0.0, (current_time - last_tick).total_seconds())

    effective_cap = max(1.0, phys.stamina_max + phys.bonus_stamina_capacity)
    if elapsed_seconds > 0 and phys.stamina_current < effective_cap:
        gain = (elapsed_seconds / 60.0) * regen_per_minute
        phys.stamina_current = _clamp(phys.stamina_current + gain, 0.0, effective_cap)

    phys.last_stamina_tick_at = current_time
    db.commit()
    db.refresh(phys)
    return phys


def _injury_penalty_factor(db: Session, fighter_id: int) -> float:
    active_injuries = list(
        db.scalars(
            select(FighterInjury).where(
                FighterInjury.fighter_id == fighter_id,
                FighterInjury.status != "HEALED",
            )
        ).all()
    )
    penalty = sum(0.08 * inj.severity for inj in active_injuries)
    return _clamp(1.0 - penalty, 0.4, 1.0)


def start_training_session(
    db: Session,
    fighter_id: int,
    actor_account_id: int,
    training_type: str,
    *,
    idempotency_key: str,
    now: datetime | None = None,
) -> TrainingSession:
    fighter = db.get(Fighter, fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    if fighter.account_id != actor_account_id:
        raise ForbiddenFighterError("Cannot train another account's fighter")

    normalized_type = training_type.strip().upper()
    profile = TRAINING_PROFILES.get(normalized_type)
    if profile is None:
        raise InvalidTrainingTypeError("Invalid training type")

    existing_key = db.scalar(
        select(TrainingSession).where(TrainingSession.idempotency_key == idempotency_key)
    )
    if existing_key is not None:
        return existing_key

    overlapping = db.scalar(
        select(TrainingSession.id).where(
            TrainingSession.fighter_id == fighter_id,
            TrainingSession.status == "IN_PROGRESS",
        )
    )
    if overlapping is not None:
        raise OverlappingSessionError("Active training session already in progress")

    current_time = _ensure_utc(now or datetime.now(timezone.utc))
    phys = get_or_create_physiology(db, fighter_id)

    fatigue_factor = 1.0 - (phys.fatigue / 250.0)
    injury_factor = _injury_penalty_factor(db, fighter_id)
    efficiency = _clamp(fatigue_factor * injury_factor, 0.35, 1.0)

    conditioning_discount = 1.0 - (phys.conditioning / 400.0)
    stamina_cost = round(profile["stamina"] * conditioning_discount, 2)
    if phys.stamina_current < stamina_cost:
        raise InsufficientStaminaError("Insufficient stamina for training")

    phys.stamina_current = round(max(0.0, phys.stamina_current - stamina_cost), 2)
    phys.last_stamina_tick_at = current_time

    duration_s = int(profile["duration_s"])
    exp_gain = max(1, int(round(profile["exp"] * efficiency)))

    session = TrainingSession(
        fighter_id=fighter_id,
        training_type=normalized_type,
        status="IN_PROGRESS",
        started_at=current_time,
        ends_at=current_time + timedelta(seconds=duration_s),
        duration_seconds=duration_s,
        stamina_cost=stamina_cost,
        fatigue_delta=float(profile["fatigue"]),
        exp_gain=exp_gain,
        injury_triggered=False,
        idempotency_key=idempotency_key,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def _deterministic_roll(seed_input: str) -> float:
    digest = hashlib.sha256(seed_input.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def claim_training_session(
    db: Session,
    session_id: int,
    actor_account_id: int,
    *,
    now: datetime | None = None,
) -> TrainingSession:
    session = db.get(TrainingSession, session_id)
    if session is None:
        raise SessionNotFoundError("Training session not found")

    fighter = db.get(Fighter, session.fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    if fighter.account_id != actor_account_id:
        raise ForbiddenFighterError("Cannot claim another account's training session")

    if session.status == "CLAIMED":
        raise RewardAlreadyClaimedError("Training reward already claimed")

    current_time = _ensure_utc(now or datetime.now(timezone.utc))
    if current_time < _ensure_utc(session.ends_at):
        raise SessionNotCompletedError("Training session has not finished yet")

    phys = get_or_create_physiology(db, session.fighter_id)
    profile = TRAINING_PROFILES[session.training_type]

    # Rozwój EXP i LEVEL (bez limitu i bez spadku)
    phys.exp += session.exp_gain
    while phys.exp >= phys.level * 100:
        phys.exp -= phys.level * 100
        phys.level += 1

    # Fatigue (niezależne od staminy i niezerowane przez zakup staminy)
    phys.fatigue = _clamp(phys.fatigue + session.fatigue_delta, 0.0, 100.0)

    # Umiejętności / Conditioning
    skill_attr = profile["skill"]
    skill_gain = float(profile["skill_gain"])
    if skill_attr == "conditioning":
        phys.conditioning = _clamp(phys.conditioning + skill_gain, 0.0, 100.0)
    elif skill_attr is not None:
        setattr(phys, skill_attr, getattr(phys, skill_attr) + skill_gain)

    # Rehabilitacja przy REST / RECOVERY
    if session.training_type in {"REST", "RECOVERY"}:
        reduction = 120 if session.training_type == "REST" else 360
        active_injuries = list(
            db.scalars(
                select(FighterInjury).where(
                    FighterInjury.fighter_id == session.fighter_id,
                    FighterInjury.status != "HEALED",
                )
            ).all()
        )
        for inj in active_injuries:
            inj.remaining_seconds = max(0, inj.remaining_seconds - reduction)
            if inj.remaining_seconds == 0:
                if inj.severity > 1:
                    inj.severity -= 1
                    inj.remaining_seconds = 300
                else:
                    inj.status = "HEALED"
                    inj.healed_at = current_time

    # Ryzyko powstania lub pogłębienia kontuzji
    risk = float(profile["injury_risk"])
    if risk > 0.0:
        roll = _deterministic_roll(f"{session.id}:{session.idempotency_key}:{fighter.id}")
        if roll < risk:
            session.injury_triggered = True
            part_idx = int(_deterministic_roll(f"part:{session.id}") * len(BODY_PARTS)) % len(BODY_PARTS)
            body_part = BODY_PARTS[part_idx]
            existing = db.scalar(
                select(FighterInjury).where(
                    FighterInjury.fighter_id == session.fighter_id,
                    FighterInjury.body_part == body_part,
                    FighterInjury.status != "HEALED",
                )
            )
            if existing is not None:
                existing.severity = min(3, existing.severity + 1)
                existing.remaining_seconds += 300
            else:
                db.add(
                    FighterInjury(
                        fighter_id=session.fighter_id,
                        body_part=body_part,
                        severity=1,
                        status="ACTIVE",
                        remaining_seconds=300,
                    )
                )

    session.status = "CLAIMED"
    session.claimed_at = current_time
    db.commit()
    db.refresh(session)
    return session


def rehab_injury(
    db: Session,
    injury_id: int,
    actor_account_id: int,
    *,
    seconds: int = 300,
    now: datetime | None = None,
) -> FighterInjury:
    injury = db.get(FighterInjury, injury_id)
    if injury is None:
        raise InjuryNotFoundError("Injury not found")
    fighter = db.get(Fighter, injury.fighter_id)
    if fighter is None:
        raise FighterNotFoundError("Fighter not found")
    if fighter.account_id != actor_account_id:
        raise ForbiddenFighterError("Cannot rehabilitate another account's fighter")

    current_time = _ensure_utc(now or datetime.now(timezone.utc))
    if injury.status != "HEALED":
        injury.remaining_seconds = max(0, injury.remaining_seconds - max(0, seconds))
        if injury.remaining_seconds == 0:
            if injury.severity > 1:
                injury.severity -= 1
                injury.remaining_seconds = 300
            else:
                injury.status = "HEALED"
                injury.healed_at = current_time
        db.commit()
        db.refresh(injury)
    return injury
