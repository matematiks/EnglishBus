from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_current_user
from app.models.entities import User
from app.services.unit_service import (
    ensure_course_unlocked,
    get_course_units_status,
    get_courses_with_lock_status,
    get_repetition_stats,
    get_words_by_tier,
)

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("")
def list_courses(
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Yayinlanmis kurslari toplam unite, kelime ve kilit durumu ile listeler."""
    return {"courses": get_courses_with_lock_status(db, current_user)}


@router.get("/{course_id}/units")
def get_course_units(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Oturum acmis kullanicinin kurs duraklarindaki (unitelerdeki) ilerlemesini dondurur."""
    ensure_course_unlocked(db, current_user.id, course_id)
    units = get_course_units_status(
        db,
        current_user.id,
        course_id,
        is_admin=(current_user.role == "admin"),
    )
    stats = get_repetition_stats(db, current_user.id, course_id)
    return {
        "course_id": course_id,
        "current_step": stats["current_step"],
        "daily_new_count": stats["daily_new_count"],
        "units": units,
    }


@router.get("/{course_id}/stats")
def get_course_stats(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Oturum acmis kullanicinin kurstaki tekrar seviye dagilimini dondurur."""
    ensure_course_unlocked(db, current_user.id, course_id)
    return get_repetition_stats(db, current_user.id, course_id)


@router.get("/{course_id}/words-by-tier")
def get_course_words_by_tier(
    course_id: int,
    tier: Literal["new", "mid", "mastered"] = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Secili tekrar katmanindaki (new/mid/mastered) kelimeleri listeler."""
    ensure_course_unlocked(db, current_user.id, course_id)
    words = get_words_by_tier(db, current_user.id, course_id, tier)
    return {
        "course_id": course_id,
        "tier": tier,
        "count": len(words),
        "words": words,
    }
