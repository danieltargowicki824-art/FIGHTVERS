from __future__ import annotations
from dataclasses import dataclass, field

ENGINE_VERSION = "1.0.0-1d"

@dataclass(frozen=True)
class ActionSpec:
    allowed_states: tuple[str, ...]
    stamina_cost: float
    fatigue_delta: float
    base_success: float
    damage_region: str | None
    base_damage: float
    target_state_on_success: str | None = None
    is_submission: bool = False
    is_rest: bool = False

@dataclass(frozen=True)
class FightConfig:
    rounds: int = 3
    round_seconds: int = 300
    intermission_seconds: int = 60
    ko_head_damage_threshold: float = 135.0
    tko_accumulated_damage_threshold: float = 520.0
    tko_stamina_floor_for_stoppage: float = 0.0
    submission_control_threshold: float = 54.0
    in_fight_rest_regen: float = 1.1
    intermission_regen_per_sec: float = 0.45
    intermission_fatigue_relief: float = 4.0
    intermission_sub_pressure_retention: float = 0.45
    submission_ground_control_tick: float = 0.85
    strike_damage_scale: float = 0.26
    log_aggregation_window_seconds: int = 5
    actions: dict[str, ActionSpec] = field(default_factory=lambda: {
        "JAB": ActionSpec(("STANDING", "CLINCH"), 2.2, 0.4, 0.68, "HEAD", 6.5),
        "CROSS": ActionSpec(("STANDING",), 3.6, 0.7, 0.56, "HEAD", 12.5),
        "HOOK": ActionSpec(("STANDING", "CLINCH"), 4.2, 0.85, 0.50, "HEAD", 15.0),
        "UPPERCUT": ActionSpec(("STANDING", "CLINCH"), 4.6, 0.95, 0.45, "HEAD", 17.5),
        "LOW_KICK": ActionSpec(("STANDING",), 3.8, 0.8, 0.60, "LEGS", 11.0),
        "BODY_KICK": ActionSpec(("STANDING",), 4.5, 0.95, 0.52, "BODY", 14.5),
        "HEAD_KICK": ActionSpec(("STANDING",), 6.2, 1.3, 0.34, "HEAD", 24.0),
        "TAKEDOWN": ActionSpec(("STANDING", "CLINCH"), 5.5, 1.1, 0.46, "LEGS", 5.0, target_state_on_success="GROUND"),
        "TAKEDOWN_DEFENSE": ActionSpec(("STANDING", "CLINCH"), 2.5, 0.5, 0.62, None, 0.0, target_state_on_success="STANDING"),
        "CLINCH_ENTRY": ActionSpec(("STANDING",), 3.2, 0.6, 0.58, "BODY", 3.0, target_state_on_success="CLINCH"),
        "CLINCH_EXIT": ActionSpec(("CLINCH",), 2.4, 0.4, 0.64, None, 0.0, target_state_on_success="STANDING"),
        "GROUND_CONTROL": ActionSpec(("GROUND",), 3.0, 0.6, 0.63, "BODY", 2.5, target_state_on_success="GROUND"),
        "GROUND_STRIKE": ActionSpec(("GROUND",), 4.8, 1.0, 0.55, "HEAD", 13.0),
        "SUBMISSION_ATTEMPT": ActionSpec(("CLINCH", "GROUND"), 6.5, 1.4, 0.36, "BODY", 6.0, is_submission=True),
        "SUBMISSION_DEFENSE": ActionSpec(("CLINCH", "GROUND"), 3.2, 0.7, 0.60, None, 0.0),
        "POSITION_ESCAPE": ActionSpec(("GROUND",), 4.4, 1.0, 0.48, None, 0.0, target_state_on_success="STANDING"),
        "REST": ActionSpec(("STANDING", "CLINCH", "GROUND"), 0.0, -0.8, 1.0, None, 0.0, is_rest=True),
    })

DEFAULT_FIGHT_CONFIG = FightConfig()
