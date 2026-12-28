from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class FightSimulateRequest(BaseModel):
    fighter_a_id: int = Field(gt=0)
    fighter_b_id: int = Field(gt=0)
    seed: int = Field(default=42, ge=0)
    rounds: int = Field(default=3, ge=1, le=5)

class FightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fighter_a_id: int
    fighter_b_id: int
    winner_id: int | None
    method: str
    rounds: int
    seed: int
    summary_log: str
    created_at: datetime