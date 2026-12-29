from __future__ import annotations

from typing import Any

from apps.api.modules.fights.engine.finish_model import FightOutcome, resolve_fight_with_context
from apps.api.modules.fights.engine.traits_form import FighterTrait


def simulate_fight_v2(
    *,
    seed: int,
    fighter_a_id: str,
    fighter_b_id: str,
    skill_a: float,
    skill_b: float,
    trait_a: FighterTrait | str | None = None,
    trait_b: FighterTrait | str | None = None,
    form_a: float = 0.0,
    form_b: float = 0.0,
    total_rounds: int = 3,
    h2h_fights: int = 0,
) -> dict[str, Any]:
    outcome: FightOutcome = resolve_fight_with_context(
        seed=seed,
        fighter_a_id=fighter_a_id,
        fighter_b_id=fighter_b_id,
        skill_a=skill_a,
        skill_b=skill_b,
        trait_a=trait_a,
        trait_b=trait_b,
        form_a=form_a,
        form_b=form_b,
        total_rounds=total_rounds,
        h2h_fights=h2h_fights,
    )
    return {
        "seed": seed,
        "winner_id": outcome.winner_id,
        "method": outcome.method,
        "round_ended": outcome.round_ended,
        "second_ended": outcome.second_ended,
        "events": [
            {
                "round_num": e.round_num,
                "second": e.second,
                "event_type": e.event_type.value,
                "actor_id": e.actor_id,
                "target_id": e.target_id,
                "reason": e.reason,
                "severity": e.severity,
            }
            for e in outcome.events
        ],
    }
