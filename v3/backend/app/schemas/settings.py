from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class UserSettingsResponse(BaseModel):
    theme: Literal["paper", "night"] = "paper"
    accent_id: Literal["routemaster", "park", "navy"] = "routemaster"
    auto_play: bool = True
    show_images: bool = True
    audio_speed: float = 1.0
    sentence_audio_speed: float = 1.0
    daily_goal: int = 10
    avatar: str = "🚌"
    active_course_id: Optional[int] = None


class UserSettingsUpdateRequest(BaseModel):
    theme: Optional[Literal["paper", "night"]] = None
    accent_id: Optional[Literal["routemaster", "park", "navy"]] = None
    auto_play: Optional[bool] = None
    show_images: Optional[bool] = None
    audio_speed: Optional[float] = Field(default=None, ge=0.75, le=1.25)
    sentence_audio_speed: Optional[float] = Field(default=None, ge=0.75, le=1.25)
    daily_goal: Optional[int] = Field(default=None, ge=0, le=50)
    avatar: Optional[str] = Field(default=None, max_length=16)
    active_course_id: Optional[int] = Field(default=None, ge=1)
