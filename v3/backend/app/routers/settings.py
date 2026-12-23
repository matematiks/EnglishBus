from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Course, User
from app.schemas.settings import UserSettingsResponse, UserSettingsUpdateRequest
from app.services.unit_service import ensure_course_unlocked

router = APIRouter(
    prefix="/api/user",
    tags=["settings"],
    dependencies=[Depends(get_current_user)],
)

DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "paper",
    "accent_id": "routemaster",
    "auto_play": True,
    "show_images": True,
    "audio_speed": 1.0,
    "sentence_audio_speed": 1.0,
    "daily_goal": 10,
    "avatar": "🚌",
}


def _parse_settings(user: User) -> dict[str, Any]:
    merged = dict(DEFAULT_SETTINGS)
    if user.settings_json:
        try:
            loaded = json.loads(user.settings_json)
            if isinstance(loaded, dict):
                for key in DEFAULT_SETTINGS:
                    if key in loaded:
                        merged[key] = loaded[key]
        except Exception:
            pass
    return merged


def _build_response(user: User) -> UserSettingsResponse:
    merged = _parse_settings(user)
    theme = merged["theme"] if merged["theme"] in ("paper", "night") else "paper"
    accent_id = (
        merged["accent_id"]
        if merged["accent_id"] in ("routemaster", "park", "navy")
        else "routemaster"
    )
    try:
        speed = float(merged["audio_speed"])
    except (TypeError, ValueError):
        speed = 1.0
    speed = max(0.75, min(1.25, speed))

    try:
        sentence_speed = float(merged.get("sentence_audio_speed", 1.0))
    except (TypeError, ValueError):
        sentence_speed = 1.0
    sentence_speed = max(0.75, min(1.25, sentence_speed))

    try:
        goal = int(merged["daily_goal"])
    except (TypeError, ValueError):
        goal = 10
    goal = max(0, min(50, goal))

    avatar = str(merged.get("avatar") or "🚌")[:16]

    return UserSettingsResponse(
        theme=theme,
        accent_id=accent_id,
        auto_play=bool(merged["auto_play"]),
        show_images=bool(merged["show_images"]),
        audio_speed=speed,
        sentence_audio_speed=sentence_speed,
        daily_goal=goal,
        avatar=avatar,
        active_course_id=user.active_course_id,
    )


@router.get("/settings", response_model=UserSettingsResponse)
def get_user_settings(
    current_user: User = Depends(get_current_user),
) -> UserSettingsResponse:
    return _build_response(current_user)


@router.patch("/settings", response_model=UserSettingsResponse)
def update_user_settings(
    payload: UserSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSettingsResponse:
    merged = _parse_settings(current_user)

    if payload.theme is not None:
        merged["theme"] = payload.theme
    if payload.accent_id is not None:
        merged["accent_id"] = payload.accent_id
    if payload.auto_play is not None:
        merged["auto_play"] = payload.auto_play
    if payload.show_images is not None:
        merged["show_images"] = payload.show_images
    if payload.audio_speed is not None:
        merged["audio_speed"] = round(float(payload.audio_speed), 2)
    if payload.sentence_audio_speed is not None:
        merged["sentence_audio_speed"] = round(float(payload.sentence_audio_speed), 2)
    if payload.daily_goal is not None:
        merged["daily_goal"] = int(payload.daily_goal)
    if payload.avatar is not None:
        clean_avatar = payload.avatar.strip()
        if clean_avatar:
            merged["avatar"] = clean_avatar[:16]

    if payload.active_course_id is not None:
        course = db.get(Course, payload.active_course_id)
        if course is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Seçilen kurs bulunamadı.",
            )
        ensure_course_unlocked(db, current_user.id, course.id)
        current_user.active_course_id = course.id

    current_user.settings_json = json.dumps(merged, ensure_ascii=False)
    db.commit()
    db.refresh(current_user)
    return _build_response(current_user)
