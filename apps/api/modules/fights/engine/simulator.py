from __future__ import annotations

import random
from dataclasses import dataclass

from .config import DEFAULT_FIGHT_CONFIG, ENGINE_VERSION, FightConfig
from .types import (
    FightEvent,
    FighterFightStats,
    FightSimulationResult,
    FighterSnapshot,
    FightState,
    PostFightPhysiologyDelta,
)


@dataclass
class _RuntimeFighter:
    snap: FighterSnapshot
    stamina: float
    fatigue: float
    dmg_head: float = 0.0
    dmg_body: float = 0.0
    dmg_legs: float = 0.0
    sub_pressure: float = 0.0
    stats: FighterFightStats = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.stamina = max(0.0, min(self.snap.stamina_max, self.snap.stamina_current))
        self.fatigue = max(0.0, self.snap.fatigue)
        self.stats = FighterFightStats(fighter_id=self.snap.fighter_id)

    @property
    def total_damage_taken(self) -> float:
        return self.dmg_head + self.dmg_body + self.dmg_legs

    def injury_penalty_factor(self, region: str | None) -> float:
        if not region:
            return 1.0
        sev = self.snap.active_injuries.get(region, 0)
        return max(0.55, 1.0 - 0.14 * sev)

    def effectiveness_factor(self) -> float:
        stamina_ratio = max(0.0, min(1.0, self.stamina / max(1.0, self.snap.stamina_max)))
        stamina_mult = 0.55 + 0.45 * stamina_ratio
        fatigue_mult = max(0.5, 1.0 - self.fatigue * 0.004)
        cond_mult = 0.85 + 0.25 * max(0.0, min(1.0, self.snap.conditioning / 100.0))
        return stamina_mult * fatigue_mult * cond_mult


def _choose_action(
    rng: random.Random,
    actor: _RuntimeFighter,
    opponent: _RuntimeFighter,
    state: FightState,
    cfg: FightConfig,
) -> str:
    if actor.stamina < 8.0 and rng.random() < 0.55:
        return "REST"
    candidates = [k for k, v in cfg.actions.items() if state.value in v.allowed_states]
    weights: list[float] = []
    for name in candidates:
        spec = cfg.actions[name]
        w = 1.0
        if spec.is_rest:
            w = 0.15 if actor.stamina > 25.0 else 1.4
        elif name in ("TAKEDOWN", "CLINCH_ENTRY") and actor.snap.strength_skill > actor.snap.speed_skill:
            w *= 1.35
        elif name in ("JAB", "CROSS", "LOW_KICK", "HEAD_KICK") and actor.snap.speed_skill >= actor.snap.strength_skill:
            w *= 1.25
        elif spec.is_submission and state == FightState.GROUND:
            w *= 1.2
        elif name == "POSITION_ESCAPE" and state == FightState.GROUND and opponent.stats.control_seconds > actor.stats.control_seconds:
            w *= 1.45
        if actor.stamina < spec.stamina_cost:
            w *= 0.05
        weights.append(max(0.01, w))
    return rng.choices(candidates, weights=weights, k=1)[0]



def _soft_edge(a: float, b: float, scale: float = 25.0, cap: float = 0.25) -> float:
    diff = (a - b) / max(1.0, scale)
    return max(-cap, min(cap, diff))

def simulate_fight(
    fighter_a: FighterSnapshot,
    fighter_b: FighterSnapshot,
    *,
    seed: int,
    config: FightConfig = DEFAULT_FIGHT_CONFIG,
) -> FightSimulationResult:
    if fighter_a.fighter_id == fighter_b.fighter_id:
        raise ValueError("Fighter cannot fight against themselves")

    rng = random.Random(seed)
    fa = _RuntimeFighter(fighter_a, fighter_a.stamina_current, fighter_a.fatigue)
    fb = _RuntimeFighter(fighter_b, fighter_b.stamina_current, fighter_b.fatigue)

    state = FightState.STANDING
    events: list[FightEvent] = []
    round_scores: list[dict[str, int]] = []

    winner_id: int | None = None
    method = "DRAW"
    end_round = config.rounds
    end_second = config.round_seconds

    def _append_event(ev: FightEvent) -> None:
        if events:
            prev = events[-1]
            if (
                prev.round_num == ev.round_num
                and prev.actor_id == ev.actor_id
                and prev.action == ev.action
                and prev.outcome == ev.outcome
                and abs(ev.second_in_round - prev.second_in_round) <= config.log_aggregation_window_seconds
            ):
                prev.count += 1
                prev.second_in_round = ev.second_in_round
                return
        events.append(ev)

    for rnd in range(1, config.rounds + 1):
        r_start_a_dmg = fb.total_damage_taken
        r_start_b_dmg = fa.total_damage_taken
        r_start_a_ctrl = fa.stats.control_seconds
        r_start_b_ctrl = fb.stats.control_seconds

        for sec in range(1, config.round_seconds + 1):
            if state == FightState.FINISHED:
                break

            if state == FightState.GROUND:
                tick = getattr(config, "submission_ground_control_tick", 0.85)
                edge_g = _soft_edge(fa.snap.strength_skill, fb.snap.strength_skill, scale=25.0, cap=0.25)
                if fa.snap.fighter_id < fb.snap.fighter_id:
                    fa.sub_pressure += tick * (1.0 + edge_g)
                else:
                    fb.sub_pressure += tick * (1.0 - edge_g)
                fa.stats.control_seconds += 1 if fa.snap.fighter_id < fb.snap.fighter_id else 0
                fb.stats.control_seconds += 1 if fb.snap.fighter_id <= fa.snap.fighter_id else 0

            for actor, defender in ((fa, fb), (fb, fa)):
                action = _choose_action(rng, actor, defender, state, config)
                spec = config.actions[action]

                actor.stamina = max(0.0, actor.stamina - spec.stamina_cost)
                actor.fatigue = max(0.0, actor.fatigue + spec.fatigue_delta)
                actor.stamina = min(actor.snap.stamina_max, actor.stamina + config.in_fight_rest_regen * 0.25)

                if action == "TAKEDOWN":
                    actor.stats.takedown_attempts += 1
                if spec.is_submission:
                    actor.stats.submission_attempts += 1

                skill_edge = (actor.snap.technical_skill - defender.snap.technical_skill) * 0.008
                eff_edge = (actor.effectiveness_factor() - defender.effectiveness_factor()) * 0.22
                success_prob = max(0.08, min(0.92, spec.base_success + skill_edge + eff_edge))
                succeeded = rng.random() < success_prob

                if spec.is_rest:
                    actor.stamina = min(actor.snap.stamina_max, actor.stamina + config.in_fight_rest_regen)
                    _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "SUCCESS", "fight.event.rest"))
                    continue

                if succeeded:
                    if spec.damage_region:
                        scale = getattr(config, "strike_damage_scale", 1.0)
                        eff_edge = _soft_edge(actor.effectiveness_factor(), defender.effectiveness_factor(), scale=0.45, cap=0.18)
                        dmg = spec.base_damage * scale * (0.85 + 0.15 * actor.effectiveness_factor()) * (1.0 + eff_edge) * actor.injury_penalty_factor(spec.damage_region)
                        if spec.damage_region == "HEAD":
                            defender.dmg_head += dmg
                            actor.stats.damage_dealt_head += dmg
                        elif spec.damage_region == "BODY":
                            defender.dmg_body += dmg
                            actor.stats.damage_dealt_body += dmg
                        else:
                            defender.dmg_legs += dmg
                            actor.stats.damage_dealt_legs += dmg
                        if action in ("JAB", "CROSS", "HOOK", "UPPERCUT", "LOW_KICK", "BODY_KICK", "HEAD_KICK", "GROUND_STRIKE"):
                            actor.stats.significant_strikes += 1

                    if action == "TAKEDOWN":
                        actor.stats.takedowns_landed += 1

                    if spec.target_state_on_success:
                        state = FightState(spec.target_state_on_success)

                    if spec.is_submission:
                        edge = _soft_edge(actor.snap.strength_skill + actor.snap.technical_skill, defender.snap.strength_skill + defender.snap.technical_skill, scale=40.0, cap=0.30)
                        grp_edge = _soft_edge(actor.snap.strength_skill + actor.snap.endurance_skill, defender.snap.strength_skill + defender.snap.endurance_skill, scale=35.0, cap=0.35)
                        actor.sub_pressure += max(2.0, (16.0 + 10.0 * grp_edge) * actor.effectiveness_factor() * (1.0 + edge))
                        defense_relief = (defender.snap.mental_skill + defender.snap.conditioning * 0.2) * 0.35
                        if actor.sub_pressure - defense_relief >= config.submission_control_threshold:
                            winner_id = actor.snap.fighter_id
                            method = "SUBMISSION"
                            state = FightState.FINISHED
                            end_round, end_second = rnd, sec
                            _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "FINISH", "fight.event.submission_finish"))
                            break

                    if defender.dmg_head >= config.ko_head_damage_threshold:
                        winner_id = actor.snap.fighter_id
                        method = "KO"
                        state = FightState.FINISHED
                        end_round, end_second = rnd, sec
                        _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "KO", "fight.event.ko"))
                        break

                    if (
                        (rnd >= 2 and defender.total_damage_taken >= config.tko_accumulated_damage_threshold)
                        or defender.total_damage_taken >= config.tko_accumulated_damage_threshold * 1.45
                    ):
                        winner_id = actor.snap.fighter_id
                        method = "TKO"
                        state = FightState.FINISHED
                        end_round, end_second = rnd, sec
                        _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "TKO", "fight.event.tko"))
                        break

                    _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "HIT", "fight.event.hit"))
                else:
                    actor.sub_pressure = max(0.0, actor.sub_pressure - 8.0)
                    _append_event(FightEvent(rnd, sec, actor.snap.fighter_id, action, "MISS", "fight.event.miss"))

            if state == FightState.FINISHED:
                break

        if state == FightState.FINISHED:
            break

        a_score_raw = (fb.total_damage_taken - r_start_a_dmg) + (fa.stats.control_seconds - r_start_a_ctrl) * 0.6
        b_score_raw = (fa.total_damage_taken - r_start_b_dmg) + (fb.stats.control_seconds - r_start_b_ctrl) * 0.6
        if abs(a_score_raw - b_score_raw) < 4.0:
            score_a, score_b = 10, 10
        elif a_score_raw > b_score_raw:
            score_a, score_b = 10, 9
        else:
            score_a, score_b = 9, 10
        round_scores.append({"round": rnd, "fighter_a": score_a, "fighter_b": score_b})

        if rnd < config.rounds:
            for f in (fa, fb):
                f.stamina = min(f.snap.stamina_max, f.stamina + config.intermission_seconds * config.intermission_regen_per_sec)
                f.fatigue = max(0.0, f.fatigue - config.intermission_fatigue_relief)
                retention = getattr(config, "intermission_sub_pressure_retention", 0.45)
                f.sub_pressure = max(0.0, f.sub_pressure * retention - 3.0)
                f.dmg_head *= 0.65
                f.dmg_body *= 0.85
                f.dmg_legs *= 0.85

    if state != FightState.FINISHED:
        total_a = sum(r["fighter_a"] for r in round_scores)
        total_b = sum(r["fighter_b"] for r in round_scores)
        if total_a != total_b:
            winner_id = fighter_a.fighter_id if total_a > total_b else fighter_b.fighter_id
            diff_r = abs(total_a - total_b)
            method = "DECISION_SPLIT" if diff_r == 1 else "DECISION_UNANIMOUS"
        else:
            winner_id = None
            method = "DRAW"

    for rf in (fa, fb):
        rf.stats.final_stamina = round(rf.stamina, 2)
        rf.stats.final_fatigue = round(rf.fatigue, 2)

    deltas: dict[int, PostFightPhysiologyDelta] = {}
    for rf, opp in ((fa, fb), (fb, fa)):
        new_injuries: list[dict[str, int | str]] = []
        if opp.dmg_head >= 70.0:
            new_injuries.append({"body_part": "HEAD", "severity": 2 if opp.dmg_head < 95.0 else 3})
        if opp.dmg_legs >= 55.0:
            new_injuries.append({"body_part": "LEGS", "severity": 1 if opp.dmg_legs < 80.0 else 2})
        won = winner_id == rf.snap.fighter_id
        deltas[rf.snap.fighter_id] = PostFightPhysiologyDelta(
            fighter_id=rf.snap.fighter_id,
            stamina_current=max(0.0, round(rf.stamina, 2)),
            fatigue_delta=round(max(1.0, rf.fatigue - rf.snap.fatigue), 2),
            conditioning_delta=1.0 if won else 0.4,
            exp_gain=120 if won else 60,
            new_injuries=new_injuries,
        )

    return FightSimulationResult(
        fighter_a_id=fighter_a.fighter_id,
        fighter_b_id=fighter_b.fighter_id,
        winner_fighter_id=winner_id,
        method=method,
        end_round=end_round,
        end_second=end_second,
        seed=seed,
        engine_version=ENGINE_VERSION,
        round_scores=round_scores,
        stats={fighter_a.fighter_id: fa.stats, fighter_b.fighter_id: fb.stats},
        events=events,
        physiology_deltas=deltas,
    )
