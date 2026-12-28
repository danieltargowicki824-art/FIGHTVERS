from __future__ import annotations

import pytest

from apps.api.modules.fights.engine.config import ENGINE_VERSION, FightConfig
from apps.api.modules.fights.engine.simulator import simulate_fight
from apps.api.modules.fights.engine.types import FighterSnapshot


def test_deterministic_same_seed_same_result() -> None:
    a = FighterSnapshot(fighter_id=1, ring_name="Alpha", technical_skill=18, strength_skill=16, speed_skill=17)
    b = FighterSnapshot(fighter_id=2, ring_name="Beta", technical_skill=15, strength_skill=17, speed_skill=14)
    r1 = simulate_fight(a, b, seed=4242)
    r2 = simulate_fight(a, b, seed=4242)
    assert r1.winner_fighter_id == r2.winner_fighter_id
    assert r1.method == r2.method
    assert r1.end_round == r2.end_round
    assert r1.end_second == r2.end_second
    assert r1.engine_version == ENGINE_VERSION
    assert len(r1.events) == len(r2.events)


def test_different_seeds_can_diverge() -> None:
    a = FighterSnapshot(fighter_id=1, ring_name="Alpha", technical_skill=16, strength_skill=16, speed_skill=16)
    b = FighterSnapshot(fighter_id=2, ring_name="Beta", technical_skill=16, strength_skill=16, speed_skill=16)
    outcomes = {
        (simulate_fight(a, b, seed=s).winner_fighter_id, simulate_fight(a, b, seed=s).method, simulate_fight(a, b, seed=s).end_round)
        for s in range(1, 25)
    }
    assert len(outcomes) > 1


def test_no_negative_physiology_and_self_fight_rejected() -> None:
    a = FighterSnapshot(fighter_id=7, ring_name="Solo", stamina_current=0.0, fatigue=95.0)
    res = simulate_fight(a, FighterSnapshot(fighter_id=8, ring_name="Rival", stamina_current=1.0), seed=99)
    for delta in res.physiology_deltas.values():
        assert delta.stamina_current >= 0.0
        assert delta.fatigue_delta >= 0.0
        assert delta.exp_gain > 0

    with pytest.raises(ValueError):
        simulate_fight(a, a, seed=1)


def test_ko_and_draw_decision_paths() -> None:
    a = FighterSnapshot(fighter_id=1, ring_name="Slugger", strength_skill=40, technical_skill=35, speed_skill=35)
    b = FighterSnapshot(fighter_id=2, ring_name="Glass", stamina_current=5.0, conditioning=10.0)
    ko_res = simulate_fight(a, b, seed=7, config=FightConfig(ko_head_damage_threshold=20.0))
    assert ko_res.method in ("KO", "TKO", "SUBMISSION")

    cfg_dec = FightConfig(rounds=3, round_seconds=5, ko_head_damage_threshold=999.0, tko_accumulated_damage_threshold=999.0)
    dec_res = simulate_fight(
        FighterSnapshot(10, "A"),
        FighterSnapshot(11, "B"),
        seed=123,
        config=cfg_dec,
    )
    assert dec_res.end_round == 3
    assert dec_res.method in ("DECISION_UNANIMOUS", "DRAW")


def test_serial_balance_smoke_report() -> None:
    profiles = [
        ("Striker", FighterSnapshot(1, "Striker", technical_skill=22, speed_skill=22, strength_skill=14)),
        ("Grappler", FighterSnapshot(2, "Grappler", strength_skill=24, endurance_skill=22, technical_skill=16)),
        ("Injured", FighterSnapshot(3, "Injured", technical_skill=18, active_injuries={"HEAD": 3, "LEGS": 2})),
        ("Exhausted", FighterSnapshot(4, "Exhausted", stamina_current=12.0, fatigue=80.0)),
    ]
    summary = {}
    for name_a, fa in profiles:
        wins = 0
        total = 0
        for name_b, fb in profiles:
            if name_a == name_b:
                continue
            for seed in (10, 20, 30):
                res = simulate_fight(fa, fb, seed=seed)
                total += 1
                if res.winner_fighter_id == fa.fighter_id:
                    wins += 1
        summary[name_a] = f"{wins}/{total}"
    print("SERIAL_BALANCE_SMOKE:", summary)