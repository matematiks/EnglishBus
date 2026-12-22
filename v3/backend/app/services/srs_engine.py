from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, delete, exists, func, select
from sqlalchemy.orm import Session

from app.core.config import settings, version_asset_url
from app.models.entities import (
    Course,
    Unit,
    UserCourseProgress,
    UserSentenceProgress,
    UserWordProgress,
    Word,
)
from app.services.unit_service import (
    ensure_course_unlocked,
    is_user_admin,
    try_unlock_next_unit,
)

logger = logging.getLogger(__name__)


def fibonacci(n: int) -> int:
    """
    1-indexed kanonik Fibonacci dizisi:
    Fib(1)=1, Fib(2)=1, Fib(3)=2, Fib(4)=3, Fib(5)=5, Fib(6)=8...
    """
    if n <= 0:
        return 0
    if n <= 2:
        return 1
    a, b = 1, 1
    for _ in range(n - 2):
        a, b = b, a + b
    return b


def get_or_create_course_progress(db: Session, user_id: int, course_id: int) -> UserCourseProgress:
    """
    Kullanicinin kurs ilerleme kaydini getirir; yoksa flush ile olusturur.
    KRITIK: Ara commit yapmaz, dis transaction atomikligini korur.
    """
    progress = db.get(UserCourseProgress, (user_id, course_id))
    if progress is None:
        progress = UserCourseProgress(
            user_id=user_id,
            course_id=course_id,
            current_step=1,
            max_open_unit_order=1,
            last_activity=datetime.now(timezone.utc),
        )
        db.add(progress)
        db.flush()
    return progress


def _serialize_card(word: Word, card_type: str, repetition_count: int, user_id: int) -> dict:
    return {
        "type": card_type,
        "word_id": word.id,
        "english": word.english,
        "turkish": word.turkish,
        "image_url": version_asset_url(word.image_url),
        "audio_en_url": version_asset_url(word.audio_en_url),
        "audio_tr_url": version_asset_url(word.audio_tr_url),
        "order_number": word.order_number,
        "repetition_count": repetition_count,
        "unit_id": word.unit_id,
        "logical_address": f"{user_id}.{word.course_id}.{word.unit_id}.{word.order_number}",
    }


def _collect_step_cards(
    db: Session,
    user_id: int,
    course: Course,
    progress: UserCourseProgress,
    step: int,
    unit_id: Optional[int],
    enforce_unit_lock: bool = True,
) -> list[dict]:
    """
    Belirli bir step icin kartlari toplar.
    Kanonik sira: REVIEW kartlari (order_number DESC) -> NEW kelime (1-4-7-10 kurali).
    """
    items: list[dict] = []

    # 1. Tekrar kartlari (next_review_step <= step)
    review_stmt = (
        select(Word, UserWordProgress.repetition_count)
        .join(UserWordProgress, UserWordProgress.word_id == Word.id)
        .where(
            UserWordProgress.user_id == user_id,
            Word.course_id == course.id,
            UserWordProgress.next_review_step <= step,
        )
        .order_by(Word.order_number.desc())
    )
    if unit_id is not None:
        review_stmt = review_stmt.where(Word.unit_id == unit_id)

    for word, rep_count in db.execute(review_stmt).all():
        items.append(_serialize_card(word, "REVIEW", int(rep_count), user_id))

    # 2. Yeni kelime (1-4-7-10 kurali veya manuel unite secimi)
    seen_subquery = select(UserWordProgress.word_id).where(UserWordProgress.user_id == user_id)

    if unit_id is not None:
        new_word = db.scalar(
            select(Word)
            .where(
                Word.course_id == course.id,
                Word.unit_id == unit_id,
                ~Word.id.in_(seen_subquery),
            )
            .order_by(Word.order_number.asc())
            .limit(1)
        )
        if new_word is not None:
            items.append(_serialize_card(new_word, "NEW", 0, user_id))
    elif (step - 1) % 3 == 0:
        new_stmt = (
            select(Word)
            .join(Unit, Unit.id == Word.unit_id)
            .where(
                Word.course_id == course.id,
                ~Word.id.in_(seen_subquery),
            )
        )
        if enforce_unit_lock:
            new_stmt = new_stmt.where(Unit.order_number <= progress.max_open_unit_order)

        new_word = db.scalar(new_stmt.order_by(Word.order_number.asc()).limit(1))
        if new_word is not None:
            items.append(_serialize_card(new_word, "NEW", 0, user_id))

    return items


def _find_next_event_step(
    db: Session,
    user_id: int,
    course: Course,
    progress: UserCourseProgress,
    current_step: int,
    unit_id: Optional[int],
    enforce_unit_lock: bool = True,
) -> Optional[int]:
    """
    Bos adimda O(1) sorgu ile en yakin gelecek olay adimini bulur.
    200-step limit hatasi olmadan sonsuz Fibonacci tekrarlarini destekler.
    """
    seen_subquery = select(UserWordProgress.word_id).where(UserWordProgress.user_id == user_id)

    review_min_stmt = (
        select(func.min(UserWordProgress.next_review_step))
        .select_from(UserWordProgress)
        .join(Word, Word.id == UserWordProgress.word_id)
        .where(
            UserWordProgress.user_id == user_id,
            Word.course_id == course.id,
            UserWordProgress.next_review_step > current_step,
        )
    )
    if unit_id is not None:
        review_min_stmt = review_min_stmt.where(Word.unit_id == unit_id)

    min_review_step = db.scalar(review_min_stmt)

    if unit_id is not None:
        # Manuel unite modunda gorulmemis kelime kalmissa mevcut adimda zaten gelirdi;
        # kalmadiysa yalnizca o unitedeki bir sonraki tekrar adimina sicranir.
        return int(min_review_step) if min_review_step is not None else None

    # Surekli modda erisilebilir yeni kelime kalmis mi kontrol et
    unseen_stmt = (
        select(Word.id)
        .join(Unit, Unit.id == Word.unit_id)
        .where(
            Word.course_id == course.id,
            ~Word.id.in_(seen_subquery),
        )
    )
    if enforce_unit_lock:
        unseen_stmt = unseen_stmt.where(Unit.order_number <= progress.max_open_unit_order)

    has_unseen = db.scalar(select(exists(unseen_stmt)))

    candidates: list[int] = []
    if min_review_step is not None:
        candidates.append(int(min_review_step))

    if has_unseen:
        rem = (current_step - 1) % 3
        if rem != 0:
            next_new_step = current_step + (3 - rem)
            candidates.append(next_new_step)

    return min(candidates) if candidates else None


def start_session(
    db: Session,
    user_id: int,
    course_id: int,
    unit_id: Optional[int] = None,
    max_items: int = settings.MAX_ITEMS_PER_SESSION,
) -> dict:
    """
    Kullanicinin aktif adimi icin calisma oturumu olusturur.
    Bos adim varsa O(1) sorguyla en yakin sonraki tekrara/yeni kelimeye sicrar.
    """
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    admin = is_user_admin(db, user_id)
    if not admin:
        ensure_course_unlocked(db, user_id, course_id)

    enforce_unit_lock = bool(course.lock_units and not admin)
    progress = get_or_create_course_progress(db, user_id, course_id)

    if unit_id is not None:
        unit = db.get(Unit, unit_id)
        if not unit or unit.course_id != course_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")
        if enforce_unit_lock and unit.order_number > progress.max_open_unit_order:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu ünite henüz kilitli.")

    current_step = progress.current_step
    items = _collect_step_cards(
        db,
        user_id,
        course,
        progress,
        current_step,
        unit_id,
        enforce_unit_lock=enforce_unit_lock,
    )

    if not items:
        next_step = _find_next_event_step(
            db,
            user_id,
            course,
            progress,
            current_step,
            unit_id,
            enforce_unit_lock=enforce_unit_lock,
        )
        if next_step is not None and next_step != current_step:
            progress.current_step = next_step
            progress.last_activity = datetime.now(timezone.utc)
            db.flush()
            current_step = next_step
            items = _collect_step_cards(
                db,
                user_id,
                course,
                progress,
                current_step,
                unit_id,
                enforce_unit_lock=enforce_unit_lock,
            )

    total_available = len(items)
    has_more = total_available > max_items
    if has_more:
        items = items[:max_items]

    active_unit_id = unit_id if unit_id is not None else (items[0]["unit_id"] if items else None)
    from app.services.unit_service import calc_unit_progress

    unit_progress = calc_unit_progress(db, user_id, active_unit_id) if active_unit_id else None

    db.commit()

    return {
        "current_step": current_step,
        "items": items,
        "total_count": len(items),
        "total_available": total_available,
        "has_more": has_more,
        "active_unit_id": active_unit_id,
        "unit_progress": unit_progress,
    }


def complete_session(
    db: Session,
    user_id: int,
    course_id: int,
    completed_word_ids: list[int],
    expected_step: Optional[int] = None,
    unit_id: Optional[int] = None,
) -> dict:
    """
    Tamamlanan kartlari tek atomik transaction icinde gunceller.
    Idempotency, Fibonacci tekrar araligi, Avalanche Guard ve unite kilidi burada calisir.
    """
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadi.")

    admin = is_user_admin(db, user_id)
    if not admin:
        ensure_course_unlocked(db, user_id, course_id)

    enforce_unit_lock = bool(course.lock_units and not admin)

    try:
        progress = get_or_create_course_progress(db, user_id, course_id)
        current_step = progress.current_step

        if enforce_unit_lock and unit_id is not None:
            unit = db.get(Unit, unit_id)
            if not unit or unit.course_id != course_id:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")
            if unit.order_number > progress.max_open_unit_order:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu ünite henüz kilitli.")

        if expected_step is not None and expected_step != current_step:
            db.rollback()
            return {
                "status": "success",
                "already_completed": True,
                "new_step": current_step,
                "words_updated": 0,
                "daily_new_count": _count_daily_new(db, user_id, course_id),
                "unlocked_next_unit": False,
            }

        # Tekrarlanan ID'leri sirayi koruyarak tekillestir
        unique_word_ids = list(dict.fromkeys(completed_word_ids))
        if not unique_word_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tamamlanacak en az bir kelime ID'si gönderilmelidir.",
            )

        valid_words = set(
            db.scalars(
                select(Word.id).where(Word.course_id == course_id, Word.id.in_(unique_word_ids))
            ).all()
        )
        if len(valid_words) != len(unique_word_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geçersiz veya bu kursa ait olmayan kelime ID'si gönderildi.",
            )

        if enforce_unit_lock and unique_word_ids:
            has_locked_word = db.scalar(
                select(
                    exists(
                        select(Word.id)
                        .join(Unit, Unit.id == Word.unit_id)
                        .where(
                            Word.id.in_(unique_word_ids),
                            Unit.order_number > progress.max_open_unit_order,
                        )
                    )
                )
            )
            if has_locked_word:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Kilitli ünitedeki kelimeler tamamlanamaz.",
                )

        now = datetime.now(timezone.utc)
        words_updated = 0

        for word_id in unique_word_ids:
            wp = db.get(UserWordProgress, (user_id, word_id))
            if wp is not None:
                # Idempotency: Bu adim icin zaten ileri tarihe planlanmissa atla
                if wp.next_review_step > current_step:
                    logger.warning(
                        "Tekrarlanan gonderim atlandi: user=%s word=%s next=%s current=%s",
                        user_id,
                        word_id,
                        wp.next_review_step,
                        current_step,
                    )
                    continue
                new_rep = wp.repetition_count + 1
                gap = fibonacci(new_rep)
                wp.repetition_count = new_rep
                wp.next_review_step = current_step + gap
                wp.last_updated = now
                words_updated += 1
            else:
                wp = UserWordProgress(
                    user_id=user_id,
                    word_id=word_id,
                    repetition_count=1,
                    next_review_step=current_step + fibonacci(1),
                    first_learned_at=now,
                    last_updated=now,
                )
                db.add(wp)
                words_updated += 1

        db.flush()

        # Avalanche Guard: Ayni adimda islenmemis overdue kart kalmissa adimi ilerletme
        overdue_stmt = (
            select(UserWordProgress.word_id)
            .join(Word, Word.id == UserWordProgress.word_id)
            .where(
                UserWordProgress.user_id == user_id,
                Word.course_id == course_id,
                UserWordProgress.next_review_step <= current_step,
            )
        )
        if unit_id is not None:
            overdue_stmt = overdue_stmt.where(Word.unit_id == unit_id)

        has_remaining_overdue = db.scalar(select(exists(overdue_stmt)))

        if not has_remaining_overdue:
            progress.current_step = current_step + 1

        progress.last_activity = now
        db.flush()

        unlocked = try_unlock_next_unit(db, user_id, course_id) if course.lock_units else False
        daily_new = _count_daily_new(db, user_id, course_id)

        db.commit()

        return {
            "status": "success",
            "already_completed": False,
            "new_step": progress.current_step,
            "words_updated": words_updated,
            "daily_new_count": daily_new,
            "unlocked_next_unit": unlocked,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


def _count_daily_new(db: Session, user_id: int, course_id: int) -> int:
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return int(
        db.scalar(
            select(func.count(UserWordProgress.word_id))
            .select_from(UserWordProgress)
            .join(Word, Word.id == UserWordProgress.word_id)
            .where(
                UserWordProgress.user_id == user_id,
                Word.course_id == course_id,
                UserWordProgress.first_learned_at >= today_start,
            )
        )
        or 0
    )


def reset_course_progress(db: Session, user_id: int, course_id: int) -> None:
    """Kullanicinin yalnizca belirtilen kurstaki kelime ve adim ilerlemesini atomik olarak sifirlar."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    try:
        course_word_ids = select(Word.id).where(Word.course_id == course_id)
        db.execute(
            delete(UserWordProgress).where(
                UserWordProgress.user_id == user_id,
                UserWordProgress.word_id.in_(course_word_ids),
            )
        )
        db.execute(
            delete(UserSentenceProgress).where(
                UserSentenceProgress.user_id == user_id,
                UserSentenceProgress.course_id == course_id,
            )
        )
        db.execute(
            delete(UserCourseProgress).where(
                UserCourseProgress.user_id == user_id,
                UserCourseProgress.course_id == course_id,
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
