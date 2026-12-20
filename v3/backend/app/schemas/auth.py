from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)
    role: Literal["student", "teacher"] = "student"
    teacher_code: Optional[str] = Field(default=None, max_length=16)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class UserMeResponse(BaseModel):
    id: int
    username: str
    role: str
    approval_status: str
    teacher_code: Optional[str] = None
    assigned_teacher_id: Optional[int] = None
    active_course_id: Optional[int] = None


class AuthResponse(BaseModel):
    status: str
    access_token: str
    token_type: str = "bearer"
    user: UserMeResponse
