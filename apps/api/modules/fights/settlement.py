from __future__ import annotations

import json
from dataclasses import asdict
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.modules.auth.models import AuditLog
from apps.api.modules.fighters.models import Fighter
from apps.api.modules.fights.engine import FightConfig, FighterSnapshot, simulate_fight
from apps.api.modules.fights.engine.adapter import simulate_fight_v2
from apps.api.modules.fights.models import Fight
from apps.api.modules.physiology.models import FighterInjury, FighterPhysiology
from apps.api.modules.seasons.models import Season, SeasonEntry
from apps.api.modules.seasons.service import record_season_fight_result


class SettlementError(Exception):
    pass


class FighterNotFoundError(SettlementError):
    pass


class FighterOwnershipError(SettlementError):
    pass


class InvalidMatchupError(SettlementError):
    pass


def _region_to_body_part(region: str) -> str:
    mapping = {
        "HEAD": "HEAD",
        "BODY": "TORSO",
        "LEGS": "LEG_L",
    }
    return mapping.get(str(region).upper(), "TORSO")


def _lock_fighters(db: Session, fighter_a_id: int, fighter_b_id: int) -> tuple[Fighter, Fighter]:
    ids = sorted((fighter_a_id, fighter_b_id))
    stmt = select(Fighter).where(Fighter.id.in_(ids)).order_by(Fighter.id.asc())
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    rows = {f.id: f for f in db.execute(stmt).scalars().all()}
    fa = rows.get(fighter_a_id)
    fb = rows.get(fighter_b_id)
    if fa is None or fb is None:
        raise FighterNotFoundError("One or both fighters not found")
    return fa, fb


def _is_injury_active(inj: FighterInjury) -> bool:
    if hasattr(inj, "is_healed"):
        return not bool(getattr(inj, "is_healed"))
    if hasattr(inj, "healed_at") and getattr(inj, "healed_at") is not None:
        return False
    if hasattr(inj, "status") and str(getattr(inj, "status")).upper() in ("HEALED", "RESOLVED", "CLOSED"):
        return False
    if hasattr(inj, "severity") and int(getattr(inj, "severity") or 0) <= 0:
        return False
    return True


def _load_physiology_and_injuries(
    db: Session, fighter_id: int
) -> tuple[FighterPhysiology, dict[str, int]]:
    phys = db.get(FighterPhysiology, fighter_id)
    if phys is None:
        phys = FighterPhysiology(fighter_id=fighter_id)
        db.add(phys)
        db.flush()

    injuries = db.execute(
        select(FighterInjury).where(FighterInjury.fighter_id == fighter_id)
    ).scalars().all()

    active_map: dict[str, int] = {}
    for inj in injuries:
        if not _is_injury_active(inj):
            continue
        key = "HEAD" if inj.body_part == "HEAD" else ("LEGS" if "LEG" in inj.body_part else "BODY")
        active_map[key] = max(active_map.get(key, 0), int(inj.severity))
    return phys, active_map


def _to_snapshot(fighter: Fighter, phys: FighterPhysiology, active_injuries: dict[str, int]) -> FighterSnapshot:
    return FighterSnapshot(
        fighter_id=fighter.id,
        ring_name=fighter.ring_name,
        technical_skill=float(getattr(phys, "technical_skill", 10.0)),
        strength_skill=float(getattr(phys, "strength_skill", 10.0)),
        speed_skill=float(getattr(phys, "speed_skill", 10.0)),
        endurance_skill=float(getattr(phys, "endurance_skill", 10.0)),
        mental_skill=float(getattr(phys, "mental_skill", 10.0)),
        conditioning=float(getattr(phys, "conditioning", 50.0)),
        stamina_current=float(getattr(phys, "stamina_current", 100.0)),
        stamina_max=float(getattr(phys, "stamina_max", 100.0)),
        fatigue=float(getattr(phys, "fatigue", 0.0)),
        active_injuries=active_injuries,
    )


def _new_injury(fighter_id: int, body_part: str, severity: int) -> FighterInjury:
    cols = FighterInjury.__table__.columns.keys()
    kwargs: dict[str, object] = {
        "fighter_id": fighter_id,
        "body_part": body_part,
        "severity": max(1, min(5, severity)),
    }
    if "source" in cols:
        kwargs["source"] = "FIGHT"
    if "status" in cols:
        kwargs["status"] = "ACTIVE"
    if "is_healed" in cols:
        kwargs["is_healed"] = False
    return FighterInjury(**kwargs)


def _active_season_ids_for_bout(db: Session, fighter_a_id: int, fighter_b_id: int) -> list[int]:
    db.flush()
    seasons = db.execute(select(Season)).scalars().all()
    active_ids: list[int] = []
    for season in seasons:
        status_val = str(getattr(season, "status", "") or "").upper()
        is_active = getattr(season, "is_active", None)
        if status_val in ("FINISHED", "COMPLETED", "CLOSED", "ARCHIVED", "CANCELLED", "ENDED"):
            continue
        if is_active is False:
            continue
        entries_a = db.scalar(
            select(SeasonEntry.id).where(
                SeasonEntry.season_id == season.id,
                SeasonEntry.fighter_id == fighter_a_id,
            )
        )
        entries_b = db.scalar(
            select(SeasonEntry.id).where(
                SeasonEntry.season_id == season.id,
                SeasonEntry.fighter_id == fighter_b_id,
            )
        )
        if entries_a is not None and entries_b is not None:
            active_ids.append(int(season.id))
    return active_ids
def settle_fight(
    db: Session,
    *,
    fighter_a_id: int,
    fighter_b_id: int,
    seed: int = 42,
    rounds: int = 3,
    actor_account_id: int | None = None,
    challenge_id: int | None = None,
    commit: bool = True,
    engine_version: str = "v1",
) -> Fight:
    if fighter_a_id == fighter_b_id:
        raise InvalidMatchupError("Fighter cannot fight themselves")

    fighter_a, fighter_b = _lock_fighters(db, fighter_a_id, fighter_b_id)

    if actor_account_id is not None and fighter_a.account_id != actor_account_id:
        raise FighterOwnershipError("Authenticated account does not own fighter_a")

    if fighter_a.weight_class != fighter_b.weight_class:
        raise InvalidMatchupError("Fighters must be in the same weight class")

    if challenge_id is not None:
        existing = db.execute(
            select(Fight).where(Fight.summary_log.contains(f'"challenge_id":{challenge_id}'))
        ).scalars().first()
        if existing is None:
            existing = db.execute(
                select(Fight).where(Fight.summary_log.contains(f'"challenge_id": {challenge_id}'))
            ).scalars().first()
        if existing is not None:
            return existing

    phys_a, inj_a = _load_physiology_and_injuries(db, fighter_a.id)
    phys_b, inj_b = _load_physiology_and_injuries(db, fighter_b.id)

    snap_a = _to_snapshot(fighter_a, phys_a, inj_a)
    snap_b = _to_snapshot(fighter_b, phys_b, inj_b)

    cfg = FightConfig(rounds=rounds)
    normalized_version = engine_version.strip().lower()
    if normalized_version not in {"v1", "v2"}:
        raise ValueError(f"Unsupported engine_version: {engine_version!r}")

    if normalized_version == "v2":
        skill_a = float(getattr(fighter_a, "rating", 100.0) or (100.0 + (fighter_a.wins - fighter_a.losses) * 5.0))
        skill_b = float(getattr(fighter_b, "rating", 100.0) or (100.0 + (fighter_b.wins - fighter_b.losses) * 5.0))
        v2_res = simulate_fight_v2(
            seed=seed,
            fighter_a_id=str(fighter_a.id),
            fighter_b_id=str(fighter_b.id),
            skill_a=skill_a,
            skill_b=skill_b,
            total_rounds=rounds,
        )
        raw_winner = v2_res.get("winner_id")
        if raw_winner == str(fighter_a.id):
            v2_winner_id = fighter_a.id
        elif raw_winner == str(fighter_b.id):
            v2_winner_id = fighter_b.id
        else:
            v2_winner_id = None

        raw_stats = v2_res.get("stats") or v2_res.get("fighter_stats") or {}
        mapped_stats: dict = {}
        if isinstance(raw_stats, dict):
            for k, v in raw_stats.items():
                key = int(k) if str(k).isdigit() else k
                mapped_stats[key] = v if isinstance(v, dict) else {"value": v}

        raw_rounds = v2_res.get("round_scores") or v2_res.get("rounds") or []
        mapped_rounds = list(raw_rounds) if isinstance(raw_rounds, list) else []

        raw_events = v2_res.get("events") or []
        mapped_events = [
            e if isinstance(e, dict) else {"event": str(e)}
            for e in (raw_events if isinstance(raw_events, list) else [])
        ][:120]

        raw_phys = v2_res.get("physiology_deltas") or {}
        mapped_phys: dict = {}
        if isinstance(raw_phys, dict):
            for k, v in raw_phys.items():
                if str(k) == str(fighter_a.id):
                    mapped_phys[fighter_a.id] = v
                elif str(k) == str(fighter_b.id):
                    mapped_phys[fighter_b.id] = v

        class _V2SimAdapter:
            engine_version = "v2"
            winner_fighter_id = v2_winner_id
            method = v2_res.get("method", "DECISION_UNANIMOUS")
            end_round = v2_res.get("round_ended", rounds)
            end_second = v2_res.get("second_ended", 0)
            round_scores = mapped_rounds
            stats = mapped_stats
            events = mapped_events
            physiology_deltas = mapped_phys

        sim = _V2SimAdapter()
    else:
        sim = simulate_fight(snap_a, snap_b, seed=seed, config=cfg)

    winner_id = sim.winner_fighter_id
    if winner_id == fighter_a.id:
        fighter_a.wins += 1
        fighter_b.losses += 1
        outcome_a, outcome_b = "WIN", "LOSS"
    elif winner_id == fighter_b.id:
        fighter_b.wins += 1
        fighter_a.losses += 1
        outcome_a, outcome_b = "LOSS", "WIN"
    else:
        fighter_a.draws += 1
        fighter_b.draws += 1
        outcome_a, outcome_b = "DRAW", "DRAW"

    for fighter, phys in ((fighter_a, phys_a), (fighter_b, phys_b)):
        delta = sim.physiology_deltas.get(fighter.id)
        if delta is None:
            continue
        if isinstance(delta, dict):
            stamina_val = float(delta.get("stamina_current", phys.stamina_current))
            fatigue_delta = float(delta.get("fatigue_delta", 0.0))
            conditioning_delta = float(delta.get("conditioning_delta", 0.0))
            exp_gain = int(delta.get("exp_gain", 0) or 0)
            new_injuries = list(delta.get("new_injuries") or [])
        else:
            stamina_val = float(delta.stamina_current)
            fatigue_delta = float(delta.fatigue_delta)
            conditioning_delta = float(delta.conditioning_delta)
            exp_gain = int(delta.exp_gain)
            new_injuries = list(delta.new_injuries)

        phys.stamina_current = max(0.0, min(float(phys.stamina_max), stamina_val))
        phys.fatigue = max(0.0, min(100.0, float(phys.fatigue) + fatigue_delta))
        phys.conditioning = max(0.0, min(100.0, float(phys.conditioning) + conditioning_delta))
        if hasattr(phys, "exp"):
            phys.exp = int(getattr(phys, "exp", 0) or 0) + exp_gain

        for inj in new_injuries:
            body_part = _region_to_body_part(str(inj.get("body_part", "TORSO")))
            severity = int(inj.get("severity", 1))
            db.add(_new_injury(fighter.id, body_part, severity))

    summary_payload = {
        "challenge_id": challenge_id,
        "engine_version": "v2" if normalized_version == "v2" else sim.engine_version,
        "end_round": sim.end_round,
        "end_second": sim.end_second,
        "round_scores": sim.round_scores,
        "stats": {str(k): (v if isinstance(v, dict) else asdict(v)) for k, v in sim.stats.items()},
        "events": [e if isinstance(e, dict) else asdict(e) for e in sim.events[:120]],
        "physiology_deltas": {str(k): (v if isinstance(v, dict) else asdict(v)) for k, v in sim.physiology_deltas.items()},
    }

    fight = Fight(
        fighter_a_id=fighter_a.id,
        fighter_b_id=fighter_b.id,
        winner_id=winner_id,
        method=sim.method,
        rounds=rounds,
        seed=seed,
        summary_log=json.dumps(summary_payload, separators=(",", ":")),
    )
    db.add(fight)
    db.flush()

    from apps.api.modules.seasons.models import SeasonFightSettlement
    for season_id in _active_season_ids_for_bout(db, fighter_a.id, fighter_b.id):
        existing_for_fight = db.scalar(
            select(SeasonFightSettlement.id).where(
                SeasonFightSettlement.season_id == season_id,
                SeasonFightSettlement.fight_id == fight.id,
            )
        )
        if existing_for_fight is None:
            record_season_fight_result(
                db,
                season_id=season_id,
                fighter_id=fighter_a.id,
                outcome=outcome_a,
                fight_id=fight.id,
                commit=False,
            )
            entry_b = db.scalar(
                select(SeasonEntry).where(
                    SeasonEntry.season_id == season_id,
                    SeasonEntry.fighter_id == fighter_b.id,
                )
            )
            if entry_b is not None:
                if outcome_b == "WIN":
                    entry_b.wins += 1
                    entry_b.points += 3
                elif outcome_b == "DRAW":
                    entry_b.draws += 1
                    entry_b.points += 1
                else:
                    entry_b.losses += 1
                db.flush()

    if actor_account_id is not None:
        audit_cols = set(AuditLog.__table__.columns.keys())
        audit_kwargs: dict[str, object] = {}
        if "actor_account_id" in audit_cols:
            audit_kwargs["actor_account_id"] = actor_account_id
        elif "account_id" in audit_cols:
            audit_kwargs["account_id"] = actor_account_id
        if "player_id" in audit_cols:
            from apps.api.modules.auth.models import Account
            acc = db.get(Account, actor_account_id)
            if acc is not None and getattr(acc, "player_id", None) is not None:
                audit_kwargs["player_id"] = acc.player_id
        if "action" in audit_cols:
            audit_kwargs["action"] = "FIGHT_SETTLED"
        if "target_type" in audit_cols:
            audit_kwargs["target_type"] = "fight"
        if "target_id" in audit_cols:
            audit_kwargs["target_id"] = str(fight.id)
        if "detail" in audit_cols:
            audit_kwargs["detail"] = json.dumps(
                {
                    "fight_id": fight.id,
                    "challenge_id": challenge_id,
                    "winner_id": winner_id,
                    "method": sim.method,
                    "seed": seed,
                },
                separators=(",", ":"),
            )
        if audit_kwargs:
            db.add(AuditLog(**audit_kwargs))
    if commit:
        db.commit()
        db.refresh(fight)
    else:
        db.flush()

        # Idempotent fight purse settlement (best-effort when owner/account ids are present)
        try:
            from apps.api.modules.economy.service import settle_fight_purse

            def _resolve_account_id(fighter_obj: object) -> int | None:
                for attr in ("owner_id", "account_id", "user_id"):
                    val = getattr(fighter_obj, attr, None)
                    if isinstance(val, int) and val > 0:
                        return val
                return None

            if winner_id is not None:
                winner_fighter = fighter_a if winner_id == fighter_a.id else fighter_b
                loser_fighter = fighter_b if winner_fighter is fighter_a else fighter_a
                winner_acc = _resolve_account_id(winner_fighter)
                loser_acc = _resolve_account_id(loser_fighter)
                if winner_acc is not None:
                    settle_fight_purse(
                        db,
                        fight_id=fight.id,
                        winner_account_id=winner_acc,
                        loser_account_id=loser_acc,
                        total_purse=1000,
                        loser_share_ratio=0.25,
                    )
        except Exception:
            pass
    return fight