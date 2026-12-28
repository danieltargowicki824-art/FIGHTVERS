from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class FightState(str, Enum):
    STANDING = "STANDING"
    CLINCH = "CLINCH"
    GROUND = "GROUND"
    FINISHED = "FINISHED"


class BodyRegion(str, Enum):
    HEAD = "HEAD"
    BODY = "BODY"
    LEGS = "LEGS"


@dataclass
class FighterSnapshot:
    fighter_id: int
    ring_name: str
    technical_skill: float = 10.0
    strength_skill: float = 10.0
    speed_skill: float = 10.0
    endurance_skill: float = 10.0
    mental_skill: float = 10.0
    conditioning: float = 50.0
    stamina_current: float = 100.0
    stamina_max: float = 100.0
    fatigue: float = 0.0
    active_injuries: dict[str, int] = field(default_factory=dict)


@dataclass
class FightEvent:
    round_num: int
    second_in_round: int
    actor_id: int
    action: str
    outcome: str
    message_key: str
    count: int = 1
    metrics: dict[str, float | int | str] = field(default_factory=dict)


@dataclass
class FighterFightStats:
    fighter_id: int
    significant_strikes: int = 0
    takedowns_landed: int = 0
    takedown_attempts: int = 0
    submission_attempts: int = 0
    control_seconds: int = 0
    damage_dealt_head: float = 0.0
    damage_dealt_body: float = 0.0
    damage_dealt_legs: float = 0.0
    final_stamina: float = 0.0
    final_fatigue: float = 0.0


@dataclass
class PostFightPhysiologyDelta:
    fighter_id: int
    stamina_current: float
    fatigue_delta: float
    conditioning_delta: float
    exp_gain: int
    new_injuries: list[dict[str, int | str]]


@dataclass
class FightSimulationResult:
    fighter_a_id: int
    fighter_b_id: int
    winner_fighter_id: int | None
    method: str
    end_round: int
    end_second: int
    seed: int
    engine_version: str
    round_scores: list[dict[str, int]]
    stats: dict[int, FighterFightStats]
    events: list[FightEvent]
    physiology_deltas: dict[int, PostFightPhysiologyDelta]
