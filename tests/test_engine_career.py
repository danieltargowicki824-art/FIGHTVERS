from __future__ import annotations

import random

from apps.api.modules.fights.engine.adapter import simulate_fight_v2
from apps.api.modules.fights.engine.judging import DecisionMethod, score_three_judges
from career.cards_and_recovery import (
    BoutCardSlot,
    FederationTier,
    InjuryState,
    evaluate_bout_entry,
    scaled_opponent_rating,
    training_gain,
)


def test_simulate_fight_v2_is_deterministic() -> None:
    kwargs = dict(
        seed=20261229,
        fighter_a_id="a",
        fighter_b_id="b",
        skill_a=84.0,
        skill_b=81.5,
        trait_a="HEAVY_HANDS",
        trait_b="IRON_CHIN",
        form_a=2.5,
        form_b=-1.5,
        h2h_fights=1,
    )
    assert simulate_fight_v2(**kwargs) == simulate_fight_v2(**kwargs)


def test_judging_deduction_can_flip_decision() -> None:
    clean = score_three_judges(
        random.Random(7),
        "a",
        "b",
        [0.06, -0.05, 0.04],
        deductions_a=0,
        deductions_b=0,
    )
    penalized = score_three_judges(
        random.Random(7),
        "a",
        "b",
        [0.06, -0.05, 0.04],
        deductions_a=2,
        deductions_b=0,
    )
    assert clean.winner_id == "a"
    assert penalized.method in (DecisionMethod.UNANIMOUS, DecisionMethod.SPLIT, DecisionMethod.DRAW)
    assert penalized.winner_id != "a"


def test_career_injury_and_short_notice() -> None:
    slot = BoutCardSlot(
        slot_id="slot-1",
        date_iso="2026-12-29",
        venue="Arena",
        tier=FederationTier.PRO_LEAGUE,
        opponent_id="opp-1",
        opponent_rating=80.0,
        opponent_trait="IRON_CHIN",
        payout_base=10000,
        is_short_notice=True,
    )
    allowed, form_delta, payout, _ = evaluate_bout_entry(None, slot)
    assert allowed is True
    assert payout == 13500
    assert form_delta == -3.5

    severe_injury = InjuryState("BROW_CUT", 0.85, 14, 0.12)
    blocked, _, _, _ = evaluate_bout_entry(severe_injury, slot, force_risk=False)
    forced, _, _, _ = evaluate_bout_entry(severe_injury, slot, force_risk=True)
    assert blocked is False
    assert forced is True

    assert training_gain(65.0) == 2.0
    assert training_gain(96.0) < training_gain(75.0)
    assert scaled_opponent_rating(75.0, 90.0, FederationTier.WORLD_CHAMP) >= 88.0
