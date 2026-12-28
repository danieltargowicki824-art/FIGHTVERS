from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

WeightClass = Literal["LW", "WW", "MW", "LHW", "HW"]
Stance = Literal["ORTHODOX", "SOUTHPAW", "SWITCH"]

class FighterCreateRequest(BaseModel):
    account_id: int = Field(gt=0)
    ring_name: str = Field(min_length=2, max_length=50)
    weight_class: WeightClass
    stance: Stance = "ORTHODOX"

class FighterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    account_id: int
    ring_name: str
    weight_class: str
    stance: str
    wins: int
    losses: int
    draws: int
    created_at: datetime