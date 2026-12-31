from typing import Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class ChallengeCreateRequest(BaseModel):
    entry_fee: int = Field(default=0, ge=0)
    challenger_fighter_id: int = Field(gt=0)
    challenged_fighter_id: int = Field(gt=0)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    rounds: int = Field(default=3, ge=1, le=5)

class ChallengeResponse(BaseModel):
    entry_fee: int = 0
    model_config = ConfigDict(from_attributes=True)
    id: int
    challenger_fighter_id: int
    challenged_fighter_id: int
    seed: int
    rounds: int
    status: str
    fight_id: int | None
    created_at: datetime

class ChallengeAcceptRequest(BaseModel):
    engine_version: Literal["v1", "v2"] | None = None
