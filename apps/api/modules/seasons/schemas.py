from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class SeasonCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=80)
    weight_class: str = Field(min_length=2, max_length=16)

class SeasonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    weight_class: str
    status: str
    created_at: datetime