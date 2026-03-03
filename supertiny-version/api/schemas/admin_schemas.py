from pydantic import BaseModel, Field
from typing import Optional


class UserCreate(BaseModel):
    user: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=4, max_length=128)
    role: str = Field(default="client", pattern="^(admin|client)$")


class UserId(BaseModel):
    id: Optional[int] = None
    user: Optional[str] = None


class UserOut(BaseModel):
    id: int
    user: str
    role: str


class ChangePassword(BaseModel):
    user_id: UserId
    new_password: str = Field(..., min_length=4, max_length=128)
    new_role: Optional[str] = Field(default=None, pattern="^(admin|client)$")
