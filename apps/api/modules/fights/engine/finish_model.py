from __future__ import annotations

import random
from dataclasses import dataclass

from apps.api.modules.fights.engine.events import (
    EventType,
    FightEvent,
    MatchContext,
    check_doctor_stoppage,
)
from apps.api.modules.fights.engine.judging import DecisionMethod, score_three_judges
from apps.api.modules.fights.engine.traits_form import (
    FighterTrait,
    compute_trait_form_modifiers,
)


@dataclass(frozen=True)
class FightOutcome:
    winner_id: str | None
    method: str
    round_ended: int
    second_ended: int
    events: tuple[FightEvent, ...]


def resolve_fight_with_context(
    seed: int,
    fighter_a_id: str,
    fighter_b_id: str,
    skill_a: float,
    skill_b: float,
    trait_a: FighterTrait | str | None,
    trait_b: FighterTrait | str | None,
    form_a: float = 0.0,
    form_b: float = 0.0,
    total_rounds: int = 3,
    h2h_fights: int = 0,
    base_ko_rate: float = 0.24,
    base_sub_rate: float = 0.16,
) -> FightOutcome:
    rng = random.Random(seed)
    ctx = MatchContext({}, {}, {}, {}, h2h_fights=h2h_fights)

    round_edges_a: list[float] = []
    events: list[FightEvent] = []
    dmg_a = 0.0
    dmg_b = 0.0

    for rnd in range(1, total_rounds + 1):
        mod_a = compute_trait_form_modifiers(
            trait_a,
            form_delta=form_a,
            round_num=rnd,
            total_rounds=total_rounds,
            damage_ratio=min(1.0, dmg_a / 100.0),
            h2h_adaptation=0.45 * h2h_fights,
        )
        mod_b = compute_trait_form_modifiers(
            trait_b,
            form_delta=form_b,
            round_num=rnd,
            total_rounds=total_rounds,
            damage_ratio=min(1.0, dmg_b / 100.0),
            h2h_adaptation=-0.25 * h2h_fights,
        )

        eff_a = skill_a + mod_a.effective_skill_delta
        eff_b = skill_b + mod_b.effective_skill_delta
        skill_gap = (eff_a - eff_b) * 0.015

        edge_a = rng.gauss(skill_gap, 0.21)
        if rnd >= 2:
            edge_a += mod_a.late_round_edge - mod_b.late_round_edge
        round_edges_a.append(edge_a)

        # Wewnatrzrundowy finisz (KO/TKO lub SUB)
        round_scale = 0.72 + 0.14 * (rnd - 1)
        ko_prob_a = max(0.0, (base_ko_rate / total_rounds) * round_scale * mod_a.strike_damage_mult / max(0.5, mod_b.head_ko_resist_mult))
        ko_prob_b = max(0.0, (base_ko_rate / total_rounds) * round_scale * mod_b.strike_damage_mult / max(0.5, mod_a.head_ko_resist_mult))
        sub_prob_a = max(0.0, (base_sub_rate / total_rounds) * round_scale / max(0.5, mod_b.sub_defense_mult))
        sub_prob_b = max(0.0, (base_sub_rate / total_rounds) * round_scale / max(0.5, mod_a.sub_defense_mult))

        dmg_a += max(0.0, 12.0 + edge_a * 14.0) * mod_a.comeback_damage_mult
        dmg_b += max(0.0, 12.0 - edge_a * 14.0) * mod_b.comeback_damage_mult

        roll = rng.random()
        sec = rng.randint(35, 295)
        if roll < ko_prob_a:
            return FightOutcome(fighter_a_id, "KO_TKO", rnd, sec, tuple(events))
        if roll < ko_prob_a + ko_prob_b:
            return FightOutcome(fighter_b_id, "KO_TKO", rnd, sec, tuple(events))
        if roll < ko_prob_a + ko_prob_b + sub_prob_a:
            return FightOutcome(fighter_a_id, "SUB", rnd, sec, tuple(events))
        if roll < ko_prob_a + ko_prob_b + sub_prob_a + sub_prob_b:
            return FightOutcome(fighter_b_id, "SUB", rnd, sec, tuple(events))

        doc_b = check_doctor_stoppage(rng, ctx, rnd, fighter_b_id, fighter_a_id)
        if doc_b is not None:
            events.append(doc_b)
            return FightOutcome(fighter_a_id, "TKO_DOCTOR", rnd, 300, tuple(events))

        doc_a = check_doctor_stoppage(rng, ctx, rnd, fighter_a_id, fighter_b_id)
        if doc_a is not None:
            events.append(doc_a)
            return FightOutcome(fighter_b_id, "TKO_DOCTOR", rnd, 300, tuple(events))

    dec = score_three_judges(
        rng,
        fighter_a_id,
        fighter_b_id,
        round_edges_a,
        deductions_a=ctx.point_deductions_by_fighter.get(fighter_a_id, 0),
        deductions_b=ctx.point_deductions_by_fighter.get(fighter_b_id, 0),
    )
    method = "DEC" if dec.method in (DecisionMethod.UNANIMOUS, DecisionMethod.SPLIT) else "DRAW"
    return FightOutcome(dec.winner_id, method, total_rounds, 300, tuple(events))
