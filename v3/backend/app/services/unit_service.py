from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.core.config import version_asset_url
from app.models.entities import Course, Unit, User, UserCourseProgress, UserWordProgress, Word

logger = logging.getLogger(__name__)

MASTERED_MIN_REPETITIONS = 5
PERMANENT_MIN_REPETITIONS = 8
UNIT_UNLOCK_PREV_PERMANENT_PCT = 25.0
UNIT_UNLOCK_TWO_BACK_PERMANENT_PCT = 100.0
COURSE_UNLOCK_PREV_PERMANENT_PCT = 100.0


def is_user_admin(db: Session, user_id: int) -> bool:
    """Kullanicinin admin rolune sahip olup olmadigini dondurur."""
    return db.scalar(select(User.role).where(User.id == user_id)) == "admin"


def _build_progress_dict(total: int, seen: int, mastered: int, permanent: int = 0) -> dict:
    if total == 0:
        return {
            "total": 0,
            "seen": 0,
            "mastered": 0,
            "permanent": 0,
            "seen_percentage": 100.0,
            "mastered_percentage": 100.0,
            "permanent_percentage": 100.0,
        }
    return {
        "total": total,
        "seen": seen,
        "mastered": mastered,
        "permanent": permanent,
        "seen_percentage": round(seen / total * 100.0, 1),
        "mastered_percentage": round(mastered / total * 100.0, 1),
        "permanent_percentage": round(permanent / total * 100.0, 1),
    }


def calc_unit_progress(db: Session, user_id: int, unit_id: int) -> dict:
    """
    Uc kademeli unite ilerleme hesabi:
    - seen: repetition_count >= 1
    - mastered (Gelisen+): repetition_count >= 5
    - permanent (Kalici): repetition_count >= 8
    Bos uniteler (total=0) deadlock onlemek icin %100 sayilir.
    """
    row = db.execute(
        select(
            func.count(Word.id).label("total"),
            func.sum(case((func.coalesce(UserWordProgress.repetition_count, 0) >= 1, 1), else_=0)).label("seen"),
            func.sum(
                case((func.coalesce(UserWordProgress.repetition_count, 0) >= MASTERED_MIN_REPETITIONS, 1), else_=0)
            ).label("mastered"),
            func.sum(
                case((func.coalesce(UserWordProgress.repetition_count, 0) >= PERMANENT_MIN_REPETITIONS, 1), else_=0)
            ).label("permanent"),
        )
        .outerjoin(
            UserWordProgress,
            and_(UserWordProgress.word_id == Word.id, UserWordProgress.user_id == user_id),
        )
        .where(Word.unit_id == unit_id)
    ).one()

    total = int(row.total or 0)
    seen = int(row.seen or 0)
    mastered = int(row.mastered or 0)
    permanent = int(row.permanent or 0)
    return _build_progress_dict(total, seen, mastered, permanent)


def try_unlock_next_unit(db: Session, user_id: int, course_id: int) -> bool:
    """
    Kurstaki kilitli sonraki uniteleri acma kurallari (transaction icinde, commit etmez):
    - Unit 2 icin: Unit 1 Kalici (rep >= 8) >= %25
    - Unit k+2 (k>=1, ornegin 1->3, 2->4) icin:
      Unit k Kalici >= %100 VE Unit k+1 Kalici >= %25
    """
    progress = db.get(UserCourseProgress, (user_id, course_id))
    if not progress:
        return False

    unlocked_any = False
    while True:
        max_open = progress.max_open_unit_order

        current_unit = db.scalar(
            select(Unit).where(Unit.course_id == course_id, Unit.order_number == max_open)
        )
        if not current_unit:
            break

        next_unit = db.scalar(
            select(Unit).where(Unit.course_id == course_id, Unit.order_number == max_open + 1)
        )
        if not next_unit:
            break

        current_prog = calc_unit_progress(db, user_id, current_unit.id)
        can_unlock = False

        if max_open == 1:
            can_unlock = current_prog["permanent_percentage"] >= UNIT_UNLOCK_PREV_PERMANENT_PCT
        else:
            prev_unit = db.scalar(
                select(Unit).where(Unit.course_id == course_id, Unit.order_number == max_open - 1)
            )
            if prev_unit:
                prev_prog = calc_unit_progress(db, user_id, prev_unit.id)
                can_unlock = (
                    prev_prog["permanent_percentage"] >= UNIT_UNLOCK_TWO_BACK_PERMANENT_PCT
                    and current_prog["permanent_percentage"] >= UNIT_UNLOCK_PREV_PERMANENT_PCT
                )

        if not can_unlock:
            break

        progress.max_open_unit_order = max_open + 1
        db.flush()
        logger.info("Unite acildi: user=%s course=%s max_open=%s", user_id, course_id, max_open + 1)
        unlocked_any = True

    return unlocked_any


def _get_course_permanent_counts(db: Session, user_id: int) -> dict[int, int]:
    """Kullanicinin kurs bazinda Kalici (rep >= 8) kelime sayilarini dondurur."""
    rows = db.execute(
        select(Word.course_id, func.count(Word.id).label("perm_count"))
        .join(UserWordProgress, UserWordProgress.word_id == Word.id)
        .where(
            UserWordProgress.user_id == user_id,
            UserWordProgress.repetition_count >= PERMANENT_MIN_REPETITIONS,
        )
        .group_by(Word.course_id)
    ).all()
    return {int(r.course_id): int(r.perm_count or 0) for r in rows}


def get_courses_with_lock_status(db: Session, user: Optional[User]) -> list[dict]:
    """
    Yayinlanmis kurslari sirali kilit durumu ve Kalici ilerleme yuzdeleriyle dondurur.
    - Admin kullanici icin hicbir kurs kilitli degildir.
    - Admin disi kullanicilar icin 1. kurs aciktir; sonraki her kurs, onceki kursun
      %100 Kalici (rep >= 8) seviyesinde tamamlanmasini bekler.
    """
    rows = db.execute(
        select(
            Course.id,
            Course.name,
            Course.slug,
            Course.level,
            Course.description,
            Course.order_number,
            Course.lock_units,
            func.count(func.distinct(Unit.id)).label("unit_count"),
            func.count(func.distinct(Word.id)).label("total_words"),
        )
        .outerjoin(Unit, Unit.course_id == Course.id)
        .outerjoin(Word, Word.course_id == Course.id)
        .where(Course.is_published.is_(True))
        .group_by(Course.id)
        .order_by(Course.order_number.asc(), Course.id.asc())
    ).all()

    perm_map = _get_course_permanent_counts(db, user.id) if user is not None else {}
    admin = bool(user is not None and user.role == "admin")

    courses: list[dict] = []
    prev_unlocked = True
    prev_completed = True
    prev_name: Optional[str] = None

    for idx, r in enumerate(rows):
        total_words = int(r.total_words or 0)
        perm_count = int(perm_map.get(r.id, 0)) if user is not None else 0
        perm_pct = 100.0 if total_words == 0 else round(perm_count / total_words * 100.0, 1)
        is_completed = (total_words == 0) or (perm_count >= total_words)

        is_free_course = not bool(r.lock_units)
        if is_free_course or idx == 0 or admin:
            is_locked = False
            lock_reason = None
        else:
            is_locked = not (prev_unlocked and prev_completed)
            lock_reason = (
                f'Bu kursu açmak için "{prev_name}" kursundaki tüm kelimelerin %100 Kalıcı (8+ tekrar) seviyesine ulaşması gerekir.'
                if is_locked
                else None
            )

        courses.append({
            "id": r.id,
            "name": r.name,
            "slug": r.slug,
            "level": r.level,
            "description": r.description,
            "order_number": r.order_number,
            "lock_units": bool(r.lock_units),
            "unit_count": int(r.unit_count or 0),
            "total_words": total_words,
            "is_locked": is_locked,
            "lock_reason": lock_reason,
            "permanent_count": perm_count,
            "permanent_percentage": perm_pct,
            "is_completed": is_completed,
        })

        if not is_free_course:
            prev_unlocked = not is_locked
            prev_completed = is_completed
            prev_name = r.name

    return courses


def ensure_course_unlocked(db: Session, user_id: int, course_id: int) -> None:
    """
    Admin disi kullanicinin belirtilen kursa erisimi olup olmadigini dogrular.
    Onceki kurslardan biri %100 Kalici (8+ tekrar) degilse 403 firlatir.
    """
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    if is_user_admin(db, user_id):
        return

    if not course.is_published:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu kurs yayında değil.")

    if not bool(course.lock_units):
        return

    published_rows = db.execute(
        select(
            Course.id,
            Course.name,
            Course.lock_units,
            func.count(Word.id).label("total_words"),
        )
        .outerjoin(Word, Word.course_id == Course.id)
        .where(Course.is_published.is_(True))
        .group_by(Course.id, Course.name, Course.lock_units, Course.order_number)
        .order_by(Course.order_number.asc(), Course.id.asc())
    ).all()

    perm_map = _get_course_permanent_counts(db, user_id)

    for prev in published_rows:
        if prev.id == course_id:
            return
        if not bool(prev.lock_units):
            continue
        prev_total = int(prev.total_words or 0)
        prev_perm = int(perm_map.get(prev.id, 0))
        if prev_total > 0 and prev_perm < prev_total:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f'Bu kurs henüz kilitli. Önce "{prev.name}" kursunu %100 Kalıcı (8+ tekrar) seviyede tamamlayın.',
            )


def get_course_units_status(
    db: Session,
    user_id: int,
    course_id: int,
    is_admin: Optional[bool] = None,
) -> list[dict]:
    """Tek GROUP BY sorgusu ile kurstaki tum unitelerin ilerleme ve kilit durumunu dondurur."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    admin = is_user_admin(db, user_id) if is_admin is None else is_admin
    progress = db.get(UserCourseProgress, (user_id, course_id))
    max_open = progress.max_open_unit_order if progress else 1

    rows = db.execute(
        select(
            Unit.id,
            Unit.name,
            Unit.stop_label,
            Unit.order_number,
            func.count(Word.id).label("total"),
            func.sum(case((func.coalesce(UserWordProgress.repetition_count, 0) >= 1, 1), else_=0)).label("seen"),
            func.sum(
                case((func.coalesce(UserWordProgress.repetition_count, 0) >= MASTERED_MIN_REPETITIONS, 1), else_=0)
            ).label("mastered"),
            func.sum(
                case((func.coalesce(UserWordProgress.repetition_count, 0) >= PERMANENT_MIN_REPETITIONS, 1), else_=0)
            ).label("permanent"),
        )
        .outerjoin(Word, Word.unit_id == Unit.id)
        .outerjoin(
            UserWordProgress,
            and_(UserWordProgress.word_id == Word.id, UserWordProgress.user_id == user_id),
        )
        .where(Unit.course_id == course_id)
        .group_by(Unit.id, Unit.name, Unit.stop_label, Unit.order_number)
        .order_by(Unit.order_number.asc())
    ).all()

    units: list[dict] = []
    for row in rows:
        prog = _build_progress_dict(
            int(row.total or 0),
            int(row.seen or 0),
            int(row.mastered or 0),
            int(row.permanent or 0),
        )
        is_locked = False if admin else bool(course.lock_units and row.order_number > max_open)
        if not is_locked:
            lock_reason = None
        elif row.order_number == 2:
            lock_reason = "Bu durağı açmak için 1. durağın en az %25'i Kalıcı (8+ tekrar) seviyesine ulaşmalı."
        else:
            lock_reason = (
                f"Bu durağı açmak için {row.order_number - 2}. durak %100 Kalıcı ve "
                f"{row.order_number - 1}. durak en az %25 Kalıcı (8+ tekrar) olmalı."
            )

        units.append({
            "unit_id": row.id,
            "name": row.name,
            "stop_label": row.stop_label or f"Stop {row.order_number:02d}",
            "order_number": row.order_number,
            "status": "LOCKED" if is_locked else "OPEN",
            "is_locked": is_locked,
            "lock_reason": lock_reason,
            "progress": prog,
        })

    return units


def get_repetition_stats(db: Session, user_id: int, course_id: int) -> dict:
    """Kullanicinin kurstaki tekrar seviye dagilimini ve gunluk yeni kelime sayisini dondurur."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    total_words = int(
        db.scalar(select(func.count(Word.id)).where(Word.course_id == course_id)) or 0
    )

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    agg = db.execute(
        select(
            func.sum(
                case(
                    (and_(UserWordProgress.repetition_count >= 1, UserWordProgress.repetition_count <= 4), 1),
                    else_=0,
                )
            ).label("new_seen"),
            func.sum(
                case(
                    (and_(UserWordProgress.repetition_count >= 5, UserWordProgress.repetition_count <= 7), 1),
                    else_=0,
                )
            ).label("mid_level"),
            func.sum(case((UserWordProgress.repetition_count >= 8, 1), else_=0)).label("mastered"),
            func.sum(case((UserWordProgress.repetition_count >= 1, 1), else_=0)).label("total_seen"),
            func.sum(
                case((UserWordProgress.first_learned_at >= today_start, 1), else_=0)
            ).label("daily_new"),
        )
        .select_from(UserWordProgress)
        .join(Word, Word.id == UserWordProgress.word_id)
        .where(UserWordProgress.user_id == user_id, Word.course_id == course_id)
    ).one()

    course_prog = db.get(UserCourseProgress, (user_id, course_id))
    total_seen = int(agg.total_seen or 0)

    return {
        "course_id": course_id,
        "current_step": course_prog.current_step if course_prog else 1,
        "max_open_unit_order": course_prog.max_open_unit_order if course_prog else 1,
        "total_words": total_words,
        "total_seen": total_seen,
        "progress_percentage": round(total_seen / total_words * 100.0, 1) if total_words > 0 else 0.0,
        "new_seen": int(agg.new_seen or 0),
        "mid_level": int(agg.mid_level or 0),
        "mastered": int(agg.mastered or 0),
        "daily_new_count": int(agg.daily_new or 0),
    }


def get_words_by_tier(db: Session, user_id: int, course_id: int, tier: str) -> list[dict]:
    """Secili katmana (new: 1-4, mid: 5-7, mastered: 8+) ait kullanici kelimelerini sirali dondurur."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    if tier == "new":
        tier_filter = and_(UserWordProgress.repetition_count >= 1, UserWordProgress.repetition_count <= 4)
    elif tier == "mid":
        tier_filter = and_(UserWordProgress.repetition_count >= 5, UserWordProgress.repetition_count <= 7)
    elif tier == "mastered":
        tier_filter = UserWordProgress.repetition_count >= 8
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz katman.")

    rows = db.execute(
        select(
            Word.id,
            Word.english,
            Word.turkish,
            Word.order_number,
            Word.audio_en_url,
            Word.audio_tr_url,
            Unit.name.label("unit_name"),
            Unit.stop_label.label("stop_label"),
            Unit.order_number.label("unit_order_number"),
            UserWordProgress.repetition_count,
            UserWordProgress.next_review_step,
        )
        .join(UserWordProgress, UserWordProgress.word_id == Word.id)
        .join(Unit, Unit.id == Word.unit_id)
        .where(
            UserWordProgress.user_id == user_id,
            Word.course_id == course_id,
            tier_filter,
        )
        .order_by(Word.order_number.asc(), Word.id.asc())
    ).all()

    return [
        {
            "word_id": int(r.id),
            "english": r.english,
            "turkish": r.turkish,
            "order_number": int(r.order_number),
            "unit_name": r.unit_name,
            "stop_label": r.stop_label or f"Stop {r.unit_order_number:02d}",
            "repetition_count": int(r.repetition_count),
            "next_review_step": int(r.next_review_step),
            "audio_en_url": version_asset_url(r.audio_en_url),
            "audio_tr_url": version_asset_url(r.audio_tr_url),
        }
        for r in rows
    ]
