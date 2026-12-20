from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class SessionStartRequest(BaseModel):
    course_id: int = Field(..., ge=1)
    unit_id: Optional[int] = Field(default=None, ge=1)


class SessionCompleteRequest(BaseModel):
    course_id: int = Field(..., ge=1)
    completed_word_ids: list[int] = Field(default_factory=list)
    expected_step: Optional[int] = Field(default=None, ge=1)
    unit_id: Optional[int] = Field(default=None, ge=1)


class ResetProgressRequest(BaseModel):
    course_id: int = Field(..., ge=1)
    password: str = Field(..., min_length=1, max_length=128)
