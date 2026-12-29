from datetime import datetime
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, computed_field

class FightSimulateRequest(BaseModel):
    fighter_a_id: int = Field(gt=0)
    fighter_b_id: int = Field(gt=0)
    seed: int = Field(default=42, ge=0)
    rounds: int = Field(default=3, ge=1, le=5)
    engine_version: Literal["v1", "v2"] = "v1"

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

    @computed_field
    @property
    def engine_version(self) -> str:
        try:
            payload = json.loads(self.summary_log)
            if isinstance(payload, dict) and payload.get("engine_version"):
                return str(payload["engine_version"])
        except Exception:
            pass
        return "v1"
