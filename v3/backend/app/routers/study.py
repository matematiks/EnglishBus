from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, verify_password
from app.models.entities import User
from app.schemas.study import ResetProgressRequest, SessionCompleteRequest, SessionStartRequest
from app.services.srs_engine import complete_session, reset_course_progress, start_session

router = APIRouter(prefix="/api/study", tags=["study"])


@router.post("/start")
def start_study_session(
    payload: SessionStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Kullanicinin kendi JWT kimligiyle calisma oturumu baslatir."""
    return start_session(
        db=db,
        user_id=current_user.id,
        course_id=payload.course_id,
        unit_id=payload.unit_id,
    )


@router.post("/complete")
def complete_study_session(
    payload: SessionCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Tamamlanan kelimeleri atomik transaction ile kaydeder."""
    return complete_session(
        db=db,
        user_id=current_user.id,
        course_id=payload.course_id,
        completed_word_ids=payload.completed_word_ids,
        expected_step=payload.expected_step,
        unit_id=payload.unit_id,
    )


@router.post("/reset")
def reset_study_progress(
    payload: ResetProgressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Parola dogrulamasiyla kullanicinin secili kurstaki ilerlemesini sifirlar."""
    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Şifre hatalı.",
        )

    reset_course_progress(db=db, user_id=current_user.id, course_id=payload.course_id)
    return {
        "status": "success",
        "message": "Kurs ilerlemesi sıfırlandı.",
        "course_id": payload.course_id,
    }
