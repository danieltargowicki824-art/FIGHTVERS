from apps.api.modules.auth.audit import record_audit_log
from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.modules.challenges.models import Challenge
from apps.api.modules.economy.service import (
    charge_challenge_entry_fee,
    refund_challenge_entry_fee,
    settle_challenge_entry_fee,
)
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.service import simulate_fight


class ChallengeNotFoundError(Exception):
    pass


class ChallengeOwnershipError(Exception):
    pass


class InvalidChallengeError(Exception):
    pass


class ChallengeStateError(Exception):
    pass


def create_challenge(
    db: Session,
    actor_account_id: int,
    challenger_fighter_id: int,
    challenged_fighter_id: int,
    seed: int = 42,
    rounds: int = 3,
    entry_fee: int = 0,
) -> Challenge:
    if challenger_fighter_id == challenged_fighter_id:
        raise InvalidChallengeError("Fighter cannot challenge themselves")

    challenger = db.get(Fighter, challenger_fighter_id)
    challenged = db.get(Fighter, challenged_fighter_id)
    if challenger is None or challenged is None:
        raise ChallengeNotFoundError("One or both fighters not found")

    if challenger.account_id != actor_account_id:
        raise ChallengeOwnershipError("Authenticated account does not own challenger fighter")

    if challenger.weight_class != challenged.weight_class:
        raise InvalidChallengeError("Fighters must be in the same weight class")

    challenge = Challenge(
        challenger_fighter_id=challenger_fighter_id,
        challenged_fighter_id=challenged_fighter_id,
        seed=seed,
        rounds=rounds,
        entry_fee=entry_fee,
        status="PENDING",
    )
    db.add(challenge)
    db.commit()
    db.refresh(challenge)

    if entry_fee > 0:
        try:
            charge_challenge_entry_fee(
                db,
                challenge_id=challenge.id,
                account_id=challenger.account_id,
                amount=entry_fee,
                role="challenger",
            )
        except Exception:
            db.delete(challenge)
            db.commit()
            raise

    db.refresh(challenge)
    return challenge


def list_challenges(db: Session, fighter_id: int | None = None) -> list[Challenge]:
    stmt = select(Challenge).order_by(Challenge.id.desc())
    if fighter_id is not None:
        stmt = stmt.where(
            (Challenge.challenger_fighter_id == fighter_id) | (Challenge.challenged_fighter_id == fighter_id)
        )
    return list(db.scalars(stmt).all())


def decline_challenge(db: Session, actor_account_id: int, challenge_id: int) -> Challenge:
    challenge = db.get(Challenge, challenge_id)
    if challenge is None:
        raise ChallengeNotFoundError("Challenge not found")
    challenged = db.get(Fighter, challenge.challenged_fighter_id)
    if challenged is None or challenged.account_id != actor_account_id:
        raise ChallengeOwnershipError("Only challenged fighter owner can decline")
    if challenge.status != "PENDING":
        raise ChallengeStateError("Challenge is not pending")

    challenger = db.get(Fighter, challenge.challenger_fighter_id)
    if challenger is not None and getattr(challenge, "entry_fee", 0) > 0:
        refund_challenge_entry_fee(
            db,
            challenge_id=challenge.id,
            account_id=challenger.account_id,
            amount=getattr(challenge, "entry_fee", 0),
        )

    challenge.status = "DECLINED"
    _actor_player_id = getattr(actor, "player_id", None) if "actor" in locals() else None
    if _actor_player_id is not None:
        record_audit_log(db, player_id=_actor_player_id, action="CHALLENGE_DECLINED", detail={"challenge_id": challenge.id})
    db.commit()
    db.refresh(challenge)
    return challenge


def accept_and_simulate_challenge(
    db: Session,
    actor_account_id: int,
    challenge_id: int,
    engine_version: str = "v1",
) -> Challenge:
    challenge = db.get(Challenge, challenge_id)
    if challenge is None:
        raise ChallengeNotFoundError("Challenge not found")
    challenged = db.get(Fighter, challenge.challenged_fighter_id)
    if challenged is None or challenged.account_id != actor_account_id:
        raise ChallengeOwnershipError("Only challenged fighter owner can accept")
    if challenge.status != "PENDING":
        raise ChallengeStateError("Challenge is not pending")

    challenger = db.get(Fighter, challenge.challenger_fighter_id)
    if challenger is None:
        raise ChallengeNotFoundError("Challenger fighter not found")

    if getattr(challenge, "entry_fee", 0) > 0:
        charge_challenge_entry_fee(
            db,
            challenge_id=challenge.id,
            account_id=challenged.account_id,
            amount=getattr(challenge, "entry_fee", 0),
            role="challenged",
        )

    try:
        fight = simulate_fight(
            db,
            fighter_a_id=challenger.id,
            fighter_b_id=challenged.id,
            seed=challenge.seed,
            rounds=challenge.rounds,
            actor_account_id=challenger.account_id,
            engine_version=engine_version,
            commit=False,
        )
        winner_account_id = None
        if getattr(fight, "winner_id", None) == challenger.id:
            winner_account_id = challenger.account_id
        elif getattr(fight, "winner_id", None) == challenged.id:
            winner_account_id = challenged.account_id

        if getattr(challenge, "entry_fee", 0) > 0:
            settle_challenge_entry_fee(
                db,
                challenge_id=challenge.id,
                entry_fee=getattr(challenge, "entry_fee", 0),
                challenger_account_id=challenger.account_id,
                challenged_account_id=challenged.account_id,
                winner_account_id=winner_account_id,
            )

        challenge.status = "COMPLETED"
        challenge.fight_id = fight.id
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(challenge)
    return challenge