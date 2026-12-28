from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class PlayerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class AccountRegisterRequest(BaseModel):
    player_id: int = Field(gt=0)
    username: str = Field(min_length=3, max_length=40)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    player_id: int
    username: str
    email: str
    status: str
    created_at: datetime

class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    account_id: int
    player_id: int
    username: str
    status: str