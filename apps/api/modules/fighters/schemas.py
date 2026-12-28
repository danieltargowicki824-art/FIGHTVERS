from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Gender = Literal["MALE", "FEMALE"]
MaleWeightClass = Literal["M_FLY", "M_BW", "M_FW", "M_LW", "M_WW", "M_MW", "M_LHW", "M_HW"]
FemaleWeightClass = Literal["W_SW", "W_FLY", "W_BW", "W_FW"]
WeightClass = MaleWeightClass | FemaleWeightClass
Stance = Literal["ORTHODOX", "SOUTHPAW", "SWITCH"]

class FighterCreateRequest(BaseModel):
    account_id: int = Field(gt=0)
    ring_name: str = Field(min_length=2, max_length=50)
    gender: Gender
    weight_class: WeightClass
    stance: Stance = "ORTHODOX"

class FighterUpdateRequest(BaseModel):
    ring_name: str | None = Field(default=None, min_length=2, max_length=50)
    weight_class: WeightClass | None = None
    stance: Stance | None = None

class FighterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    account_id: int
    ring_name: str
    gender: str
    weight_class: str
    stance: str
    wins: int
    losses: int
    draws: int
    created_at: datetime
