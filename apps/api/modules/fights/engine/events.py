from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum


class EventType(str, Enum):
    KNOCKDOWN = "KNOCKDOWN"
    CUT_OPENED = "CUT_OPENED"
    CUT_WORSENED = "CUT_WORSENED"
    DOCTOR_STOPPAGE = "DOCTOR_STOPPAGE"
    FOUL_WARNING = "FOUL_WARNING"
    FOUL_POINT_DEDUCTION = "FOUL_POINT_DEDUCTION"
    DISQUALIFICATION = "DISQUALIFICATION"
    POST_FIGHT_INJURY = "POST_FIGHT_INJURY"


@dataclass(frozen=True)
class FightEvent:
    round_num: int
    second: int
    event_type: EventType
    actor_id: str
    target_id: str
    reason: str
    severity: float = 1.0


@dataclass
class MatchContext:
    pattern_counts: dict[str, int]
    cut_level_by_fighter: dict[str, float]
    fouls_by_fighter: dict[str, int]
    point_deductions_by_fighter: dict[str, int]
    h2h_fights: int = 0

    def pattern_dampener(self, pattern_key: str) -> float:
        used = self.pattern_counts.get(pattern_key, 0)
        return max(0.65, 1.0 - 0.08 * used)

    def record_pattern(self, pattern_key: str) -> None:
        self.pattern_counts[pattern_key] = self.pattern_counts.get(pattern_key, 0) + 1


def roll_in_round_events(
    rng: random.Random,
    ctx: MatchContext,
    round_num: int,
    second: int,
    attacker_id: str,
    defender_id: str,
    strike_impact: float,
    defender_fatigue: float,
    cut_resist_mult: float,
) -> tuple[list[FightEvent], bool]:
    events: list[FightEvent] = []

    kd_chance = max(0.0, (strike_impact - 0.65) * 0.06 * (0.75 + 0.005 * defender_fatigue))
    kd_chance *= ctx.pattern_dampener(f"kd:{attacker_id}")
    if rng.random() < kd_chance:
        ctx.record_pattern(f"kd:{attacker_id}")
        events.append(
            FightEvent(
                round_num=round_num,
                second=second,
                event_type=EventType.KNOCKDOWN,
                actor_id=attacker_id,
                target_id=defender_id,
                reason="Czyste trafienie poslalo rywala na deski",
                severity=1.0,
            )
        )

    cut_gain = max(0.0, (strike_impact - 0.55) * 0.05) / max(0.5, cut_resist_mult)
    if cut_gain > 0 and rng.random() < 0.14:
        prev = ctx.cut_level_by_fighter.get(defender_id, 0.0)
        nxt = min(1.0, prev + cut_gain * 3.0)
        ctx.cut_level_by_fighter[defender_id] = nxt
        etype = EventType.CUT_OPENED if prev < 0.15 else EventType.CUT_WORSENED
        events.append(
            FightEvent(
                round_num=round_num,
                second=second,
                event_type=etype,
                actor_id=attacker_id,
                target_id=defender_id,
                reason="Rozciecie po wymianie w poldystansie",
                severity=nxt,
            )
        )

    foul_roll = rng.random()
    if foul_roll < 0.0025 * (1.0 + 0.01 * defender_fatigue):
        fouls = ctx.fouls_by_fighter.get(attacker_id, 0) + 1
        ctx.fouls_by_fighter[attacker_id] = fouls
        if fouls == 1:
            events.append(FightEvent(round_num, second, EventType.FOUL_WARNING, attacker_id, defender_id, "Ostrzezenie sedziego za faul", 0.3))
        elif fouls == 2:
            ctx.point_deductions_by_fighter[attacker_id] = ctx.point_deductions_by_fighter.get(attacker_id, 0) + 1
            events.append(FightEvent(round_num, second, EventType.FOUL_POINT_DEDUCTION, attacker_id, defender_id, "Odjecie punktu za powtorzony faul", 0.7))
        else:
            events.append(FightEvent(round_num, second, EventType.DISQUALIFICATION, attacker_id, defender_id, "Dyskwalifikacja po kolejnym faulu", 1.0))
            return events, True

    return events, False


def check_doctor_stoppage(
    rng: random.Random,
    ctx: MatchContext,
    round_num: int,
    fighter_id: str,
    opponent_id: str,
) -> FightEvent | None:
    cut = ctx.cut_level_by_fighter.get(fighter_id, 0.0)
    if cut < 0.78:
        return None
    stop_chance = (cut - 0.75) * 1.4
    if rng.random() < stop_chance:
        return FightEvent(
            round_num=round_num,
            second=300,
            event_type=EventType.DOCTOR_STOPPAGE,
            actor_id=opponent_id,
            target_id=fighter_id,
            reason="Lekarz ringowy przerwal walke z powodu rozciecia",
            severity=cut,
        )
    return None
