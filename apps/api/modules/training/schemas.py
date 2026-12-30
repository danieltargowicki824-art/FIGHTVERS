from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

TrainingType = Literal[
    "TECHNICAL",
    "STRENGTH",
    "CONDITIONING",
    "SPEED",
    "ENDURANCE",
    "MENTAL",
    "SPARRING",
    "REST",
    "RECOVERY",
]


class TrainingProfileResponse(BaseModel):
    training_type: str
    duration_s: int
    stamina: float
    fatigue: float
    exp: int
    skill: str | None = None
    skill_gain: float
    injury_risk: float


class StartTrainingRequest(BaseModel):
    fighter_id: int = Field(..., gt=0)
    training_type: TrainingType
    idempotency_key: str | None = Field(default=None, max_length=128)


class TrainingSessionResponse(BaseModel):
    id: int
    fighter_id: int
    training_type: str
    status: str
    duration_seconds: int
    started_at: datetime
    ends_at: datetime