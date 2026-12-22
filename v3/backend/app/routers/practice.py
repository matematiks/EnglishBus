from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import User
from app.schemas.practice import (
    PracticeCompleteRequest,
    PracticeCompleteResponse,
    PracticeResponse,
    PracticeSentencesRequest,
)
from app.services.practice_service import (
    complete_practice_sentences,
    generate_practice_sentences,
    get_or_create_tts_audio,
)
from app.services.unit_service import ensure_course_unlocked

router = APIRouter(tags=["practice"])


def _parse_exclude_ids(raw: Optional[str]) -> set[int]:
    if not raw:
        return set()
    parsed: set[int] = set()
    for part in raw.split(","):
        tok = part.strip()
        if not tok:
            continue
        try:
            val = int(tok)
        except ValueError:
            continue
        if val > 0:
            parsed.add(val)
    return parsed


@router.get("/api/practice/sentences", response_model=PracticeResponse)
def get_practice_sentences(
    course_id: int = Query(..., ge=1),
    limit: int = Query(8, ge=1, le=50),
    exclude_ids: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Kullanicinin ogrendigi kelimelerden V13 motoruyla cumle pratigi uretir."""
    ensure_course_unlocked(db, current_user.id, course_id)
    parsed_exclude_ids = _parse_exclude_ids(exclude_ids)
    return generate_practice_sentences(
        db=db,
        user_id=current_user.id,
        course_id=course_id,
        limit=limit,
        exclude_ids=parsed_exclude_ids or None,
    )


@router.post("/api/practice/sentences", response_model=PracticeResponse)
def post_practice_sentences(
    payload: PracticeSentencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Genis exclude_ids listesini (200 siniri olmadan) POST govdesiyle kabul eden cumle pratigi ucu."""
    ensure_course_unlocked(db, current_user.id, payload.course_id)
    parsed_exclude_ids = {i for i in payload.exclude_ids if i > 0}
    return generate_practice_sentences(
        db=db,
        user_id=current_user.id,
        course_id=payload.course_id,
        limit=payload.limit,
        exclude_ids=parsed_exclude_ids or None,
    )


@router.post("/api/practice/sentences/complete", response_model=PracticeCompleteResponse)
def post_complete_practice_sentences(
    payload: PracticeCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Tamamlanan cumleleri sinirli Fibonacci tekrar planiyla veritabanina kaydeder."""
    ensure_course_unlocked(db, current_user.id, payload.course_id)
    return complete_practice_sentences(
        db=db,
        user_id=current_user.id,
        course_id=payload.course_id,
        completed_sentence_ids=payload.completed_sentence_ids,
    )


@router.get("/api/audio/tts")
def get_tts_audio(
    text: str = Query(..., min_length=1, max_length=240),
    lang: Literal["en", "tr"] = Query("en"),
) -> Response:
    """Cumle pratiginde kullanilan dinamik TTS sesini onbellekten veya gTTS ile doner."""
    cleaned = text.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Metin boş olamaz.")

    try:
        audio_bytes = get_or_create_tts_audio(cleaned, lang)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ses üretilemedi: {exc}",
        )
