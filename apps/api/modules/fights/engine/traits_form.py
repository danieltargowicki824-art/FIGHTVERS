from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FighterTrait(str, Enum):
    HEAVY_HANDS = "HEAVY_HANDS"
    IRON_CHIN = "IRON_CHIN"
    GLASS_JAW = "GLASS_JAW"
    BIG_HEART = "BIG_HEART"
    FAST_STARTER = "FAST_STARTER"
    SLOW_STARTER = "SLOW_STARTER"


@dataclass(frozen=True)
class TraitFormModifiers:
    effective_skill_delta: float = 0.0
    strike_damage_mult: float = 1.0
    head_ko_resist_mult: float = 1.0
    cut_resist_mult: float = 1.0
    sub_defense_mult: float = 1.0
    stamina_drain_mult: float = 1.0
    round_recovery_mult: float = 1.0
    late_round_edge: float = 0.0
    comeback_damage_mult: float = 1.0
    mobility_bonus: float = 0.0


def compute_trait_form_modifiers(
    trait: FighterTrait | str | None,
    form_delta: float = 0.0,
    round_num: int = 1,
    total_rounds: int = 3,
    damage_ratio: float = 0.0,
    h2h_adaptation: float = 0.0,
) -> TraitFormModifiers:
    form = max(-8.0, min(8.0, float(form_delta)))
    skill_delta = form * 0.65 + max(-3.0, min(3.0, float(h2h_adaptation)))

    strike_dmg = 1.0 + (form * 0.012)
    ko_resist = 1.0 + (form * 0.008)
    cut_resist = 1.0 + (form * 0.008)
    sub_def = 1.0 + (form * 0.008)
    stam_drain = 1.0 - (form * 0.01)
    recovery = 1.0 + (form * 0.01)
    late_edge = 0.0
    comeback = 1.0
    mobility = 0.0

    t = (
        FighterTrait(trait)
        if isinstance(trait, str) and trait in FighterTrait._value2member_map_
        else (trait if isinstance(trait, FighterTrait) else None)
    )

    if t == FighterTrait.HEAVY_HANDS:
        strike_dmg *= 1.12
        stam_drain *= 1.05
    elif t == FighterTrait.IRON_CHIN:
        ko_resist *= 1.18
        mobility -= 0.03
    elif t == FighterTrait.GLASS_JAW:
        ko_resist *= 0.84
        mobility += 0.06
        recovery *= 1.06
    elif t == FighterTrait.BIG_HEART:
        if damage_ratio >= 0.55:
            comeback = 1.14
            sub_def *= 1.08
    elif t == FighterTrait.FAST_STARTER:
        if round_num == 1:
            strike_dmg *= 1.10
            late_edge -= 0.03
        elif round_num >= total_rounds:
            stam_drain *= 1.08
    elif t == FighterTrait.SLOW_STARTER:
        if round_num == 1:
            strike_dmg *= 0.93
        elif round_num >= 2:
            late_edge += 0.04 * (round_num - 1)
            recovery *= 1.05

    return TraitFormModifiers(
        effective_skill_delta=skill_delta,
        strike_damage_mult=strike_dmg,
        head_ko_resist_mult=ko_resist,
        cut_resist_mult=cut_resist,
        sub_defense_mult=sub_def,
        stamina_drain_mult=stam_drain,
        round_recovery_mult=recovery,
        late_round_edge=late_edge,
        comeback_damage_mult=comeback,
        mobility_bonus=mobility,
    )
