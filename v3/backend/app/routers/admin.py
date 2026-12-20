from __future__ import annotations

import json
import re
import secrets
import string
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import hash_password, require_roles
from app.models.entities import (
    AdminLog,
    BackupLog,
    Course,
    Message,
    Sentence,
    StudentGoal,
    SystemSetting,
    TeacherNote,
    TranslationCache,
    Unit,
    User,
    UserCourseProgress,
    UserWordProgress,
    Word,
    utcnow,
)
from app.routers.auth import get_system_setting
from app.schemas.admin import (
    AdminMessageSendRequest,
    BackupRestoreUploadRequest,
    CourseCreateRequest,
    CourseUpdateRequest,
    SentenceBulkCreateRequest,
    SentenceCreateRequest,
    SentenceUpdateRequest,
    SystemSettingsUpdateRequest,
    UnitCreateRequest,
    UnitUpdateRequest,
    UserPasswordResetRequest,
    UserRoleUpdateRequest,
    WordBulkCreateRequest,
    WordCreateRequest,
    WordUpdateRequest,
)
from app.services.practice_service import extract_required_words, pick_default_key_word
from app.services.unit_service import PERMANENT_MIN_REPETITIONS

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_roles("admin"))],
)


def _slugify(text: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return clean or "kurs"


def _unique_course_slug(db: Session, base_slug: str, exclude_id: Optional[int] = None) -> str:
    candidate = base_slug
    idx = 2
    while True:
        stmt = select(Course.id).where(Course.slug == candidate)
        if exclude_id is not None:
            stmt = stmt.where(Course.id != exclude_id)
        if db.scalar(stmt) is None:
            return candidate
        candidate = f"{base_slug}-{idx}"
        idx += 1


def _generate_unique_teacher_code(db: Session) -> str:
    letters = string.ascii_uppercase
    digits = string.digits
    for _ in range(100):
        code = (
            secrets.choice(letters)
            + secrets.choice(letters)
            + secrets.choice(digits)
            + secrets.choice(digits)
            + secrets.choice(digits)
        )
        exists = db.scalar(select(User.id).where(User.teacher_code == code))
        if exists is None:
            return code
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Benzersiz öğretmen kodu üretilemedi.",
    )


def _upsert_setting(db: Session, key: str, value: str) -> None:
    setting = db.get(SystemSetting, key)
    if setting is None:
        setting = SystemSetting(key=key, value=value, updated_at=utcnow())
        db.add(setting)
    else:
        setting.value = value
        setting.updated_at = utcnow()


def _log_admin_action(
    db: Session,
    admin_user: User,
    action: str,
    target_name: str = "",
    details: str = "",
) -> None:
    db.add(
        AdminLog(
            admin_id=admin_user.id,
            admin_username=admin_user.username,
            action=action,
            target_name=target_name[:200],
            details=details,
        )
    )


def _backups_dir() -> Path:
    bdir = settings.BASE_DIR / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    return bdir


def _serialize_user_row(
    user: User,
    learned_map: dict[int, int],
    mastered_map: dict[int, int],
) -> dict[str, Any]:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "approval_status": user.approval_status,
        "teacher_code": user.teacher_code,
        "assigned_teacher_id": user.assigned_teacher_id,
        "active_course_id": user.active_course_id,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "approved_at": user.approved_at.isoformat() if user.approved_at else None,
        "approved_by": user.approved_by,
        "words_learned": learned_map.get(user.id, 0),
        "mastered_words": mastered_map.get(user.id, 0),
    }


def _serialize_word(word: Word) -> dict[str, Any]:
    return {
        "id": word.id,
        "course_id": word.course_id,
        "unit_id": word.unit_id,
        "english": word.english,
        "turkish": word.turkish,
        "image_url": word.image_url,
        "audio_en_url": word.audio_en_url,
        "audio_tr_url": word.audio_tr_url,
        "order_number": word.order_number,
    }


def _parse_bulk_line(raw_line: str) -> Optional[tuple[str, str]]:
    line = raw_line.strip()
    if not line:
        return None
    for sep in (" - ", "\t", "|", " — ", " – ", "-"):
        if sep in line:
            left, right = line.split(sep, 1)
            eng = left.strip()
            tr = right.strip()
            if eng and tr:
                return eng, tr
            return None
    return None


@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)) -> dict[str, Any]:
    total_users = db.scalar(select(func.count(User.id))) or 0
    students_count = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    teachers_count = db.scalar(select(func.count(User.id)).where(User.role == "teacher")) or 0
    pending_approvals = (
        db.scalar(select(func.count(User.id)).where(User.approval_status == "pending_approval"))
        or 0
    )
    total_courses = db.scalar(select(func.count(Course.id))) or 0
    total_units = db.scalar(select(func.count(Unit.id))) or 0
    total_words = db.scalar(select(func.count(Word.id))) or 0
    total_sentences = db.scalar(select(func.count(Sentence.id))) or 0
    total_messages = db.scalar(select(func.count(Message.id))) or 0

    return {
        "total_users": total_users,
        "students_count": students_count,
        "teachers_count": teachers_count,
        "pending_approvals": pending_approvals,
        "total_courses": total_courses,
        "total_units": total_units,
        "total_words": total_words,
        "total_sentences": total_sentences,
        "total_messages": total_messages,
        "settings": {
            "require_student_approval": (
                get_system_setting(db, "require_student_approval", "false").lower() == "true"
            ),
            "maintenance_mode": (
                get_system_setting(db, "maintenance_mode", "false").lower() == "true"
            ),
            "maintenance_message": get_system_setting(
                db,
                "maintenance_message",
                "Sistem şu anda bakım modundadır. Lütfen daha sonra tekrar deneyin.",
            ),
        },
    }


@router.put("/settings")
def update_system_settings(
    payload: SystemSettingsUpdateRequest,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.require_student_approval is not None:
        _upsert_setting(
            db,
            "require_student_approval",
            "true" if payload.require_student_approval else "false",
        )
    if payload.maintenance_mode is not None:
        _upsert_setting(
            db,
            "maintenance_mode",
            "true" if payload.maintenance_mode else "false",
        )
    if payload.maintenance_message is not None:
        _upsert_setting(db, "maintenance_message", payload.maintenance_message.strip())

    _log_admin_action(
        db,
        current_admin,
        "update_settings",
        "system_settings",
        f"approval={payload.require_student_approval}, maintenance={payload.maintenance_mode}",
    )
    db.commit()
    return {
        "status": "success",
        "settings": {
            "require_student_approval": (
                get_system_setting(db, "require_student_approval", "false").lower() == "true"
            ),
            "maintenance_mode": (
                get_system_setting(db, "maintenance_mode", "false").lower() == "true"
            ),
            "maintenance_message": get_system_setting(
                db,
                "maintenance_message",
                "Sistem şu anda bakım modundadır. Lütfen daha sonra tekrar deneyin.",
            ),
        },
    }


@router.get("/users")
def list_users(
    role: Optional[str] = Query(default=None),
    approval_status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(User).order_by(User.id.asc())
    if role and role != "all":
        stmt = stmt.where(User.role == role)
    if approval_status and approval_status != "all":
        stmt = stmt.where(User.approval_status == approval_status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(or_(User.username.ilike(term), User.teacher_code.ilike(term)))

    users = list(db.scalars(stmt))

    learned_rows = db.execute(
        select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
        .where(UserWordProgress.repetition_count >= 1)
        .group_by(UserWordProgress.user_id)
    ).all()
    mastered_rows = db.execute(
        select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
        .where(UserWordProgress.repetition_count >= PERMANENT_MIN_REPETITIONS)
        .group_by(UserWordProgress.user_id)
    ).all()

    learned_map = {uid: count for uid, count in learned_rows}
    mastered_map = {uid: count for uid, count in mastered_rows}

    return {
        "users": [_serialize_user_row(u, learned_map, mastered_map) for u in users],
    }


@router.post("/users/{user_id}/approve")
def approve_user(
    user_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    target.approval_status = "approved"
    target.approved_at = utcnow()
    target.approved_by = current_admin.id
    if target.role == "teacher" and not target.teacher_code:
        target.teacher_code = _generate_unique_teacher_code(db)

    _log_admin_action(
        db,
        current_admin,
        "approve_user",
        target.username,
        f"role={target.role}, code={target.teacher_code or '-'}",
    )
    db.commit()
    db.refresh(target)
    return {
        "status": "success",
        "user": _serialize_user_row(target, {}, {}),
    }


@router.post("/users/{user_id}/reject")
def reject_user(
    user_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kendi hesabınızı reddedemezsiniz.",
        )
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    target.approval_status = "rejected"
    _log_admin_action(db, current_admin, "reject_user", target.username)
    db.commit()
    db.refresh(target)
    return {
        "status": "success",
        "user": _serialize_user_row(target, {}, {}),
    }


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdateRequest,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if user_id == current_admin.id and payload.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kendi admin rolünüzü düşüremezsiniz.",
        )

    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    old_role = target.role
    target.role = payload.role
    if payload.role == "teacher":
        if target.approval_status == "approved" and not target.teacher_code:
            target.teacher_code = _generate_unique_teacher_code(db)
    else:
        target.teacher_code = None

    _log_admin_action(
        db,
        current_admin,
        "change_role",
        target.username,
        f"{old_role} -> {payload.role}",
    )
    db.commit()
    db.refresh(target)
    return {
        "status": "success",
        "user": _serialize_user_row(target, {}, {}),
    }


@router.post("/users/{user_id}/reset-password")
def reset_user_password(
    user_id: int,
    payload: UserPasswordResetRequest,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    target.password_hash = hash_password(payload.new_password)
    _log_admin_action(db, current_admin, "reset_password", target.username)
    db.commit()
    return {"status": "success", "message": "Şifre güncellendi."}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kendi hesabınızı silemezsiniz.",
        )

    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    target_name = target.username
    db.delete(target)
    _log_admin_action(db, current_admin, "delete_user", target_name)
    db.commit()
    return {"status": "success", "deleted_id": user_id}


@router.get("/courses")
def list_admin_courses(db: Session = Depends(get_db)) -> dict[str, Any]:
    courses = list(db.scalars(select(Course).order_by(Course.order_number.asc(), Course.id.asc())))
    unit_counts = dict(
        db.execute(select(Unit.course_id, func.count(Unit.id)).group_by(Unit.course_id)).all()
    )
    word_counts = dict(
        db.execute(select(Word.course_id, func.count(Word.id)).group_by(Word.course_id)).all()
    )

    return {
        "courses": [
            {
                "id": c.id,
                "name": c.name,
                "slug": c.slug,
                "level": c.level,
                "description": c.description,
                "order_number": c.order_number,
                "lock_units": c.lock_units,
                "is_published": c.is_published,
                "unit_count": unit_counts.get(c.id, 0),
                "word_count": word_counts.get(c.id, 0),
            }
            for c in courses
        ]
    }


@router.post("/courses", status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    max_order = db.scalar(select(func.max(Course.order_number))) or 0
    order_number = payload.order_number if payload.order_number is not None else max_order + 1
    base_slug = _slugify(payload.slug or payload.name)
    unique_slug = _unique_course_slug(db, base_slug)

    course = Course(
        name=payload.name.strip(),
        slug=unique_slug,
        level=payload.level.strip() or "A1",
        description=payload.description.strip(),
        order_number=order_number,
        lock_units=payload.lock_units,
        is_published=payload.is_published,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return {
        "status": "success",
        "course": {
            "id": course.id,
            "name": course.name,
            "slug": course.slug,
            "level": course.level,
            "description": course.description,
            "order_number": course.order_number,
            "lock_units": course.lock_units,
            "is_published": course.is_published,
            "unit_count": 0,
            "word_count": 0,
        },
    }


@router.put("/courses/{course_id}")
def update_course(
    course_id: int,
    payload: CourseUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    if payload.name is not None:
        course.name = payload.name.strip()
    if payload.slug is not None:
        course.slug = _unique_course_slug(db, _slugify(payload.slug), exclude_id=course.id)
    if payload.level is not None:
        course.level = payload.level.strip() or "A1"
    if payload.description is not None:
        course.description = payload.description.strip()
    if payload.order_number is not None:
        course.order_number = payload.order_number
    if payload.lock_units is not None:
        course.lock_units = payload.lock_units
    if payload.is_published is not None:
        course.is_published = payload.is_published

    db.commit()
    db.refresh(course)
    return {
        "status": "success",
        "course": {
            "id": course.id,
            "name": course.name,
            "slug": course.slug,
            "level": course.level,
            "description": course.description,
            "order_number": course.order_number,
            "lock_units": course.lock_units,
            "is_published": course.is_published,
        },
    }


@router.delete("/courses/{course_id}")
def delete_course(
    course_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    course_name = course.name
    db.delete(course)
    _log_admin_action(db, current_admin, "delete_course", course_name)
    db.commit()
    return {"status": "success", "deleted_id": course_id}


@router.get("/courses/{course_id}/units")
def list_admin_units(course_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    units = list(
        db.scalars(
            select(Unit)
            .where(Unit.course_id == course_id)
            .order_by(Unit.order_number.asc(), Unit.id.asc())
        )
    )
    word_counts = dict(
        db.execute(
            select(Word.unit_id, func.count(Word.id))
            .where(Word.course_id == course_id)
            .group_by(Word.unit_id)
        ).all()
    )

    return {
        "units": [
            {
                "id": u.id,
                "course_id": u.course_id,
                "name": u.name,
                "stop_label": u.stop_label,
                "order_number": u.order_number,
                "word_count": word_counts.get(u.id, 0),
            }
            for u in units
        ]
    }


@router.post("/courses/{course_id}/units", status_code=status.HTTP_201_CREATED)
def create_unit(
    course_id: int,
    payload: UnitCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    max_order = (
        db.scalar(select(func.max(Unit.order_number)).where(Unit.course_id == course_id)) or 0
    )
    order_number = payload.order_number if payload.order_number is not None else max_order + 1
    clean_name = payload.name.strip()
    stop_label = (payload.stop_label or "").strip() or clean_name

    unit = Unit(
        course_id=course_id,
        name=clean_name,
        stop_label=stop_label,
        order_number=order_number,
    )
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return {
        "status": "success",
        "unit": {
            "id": unit.id,
            "course_id": unit.course_id,
            "name": unit.name,
            "stop_label": unit.stop_label,
            "order_number": unit.order_number,
            "word_count": 0,
        },
    }


@router.put("/units/{unit_id}")
def update_unit(
    unit_id: int,
    payload: UnitUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")

    if payload.name is not None:
        unit.name = payload.name.strip()
    if payload.stop_label is not None:
        unit.stop_label = payload.stop_label.strip() or unit.name
    if payload.order_number is not None:
        unit.order_number = payload.order_number

    db.commit()
    db.refresh(unit)
    return {
        "status": "success",
        "unit": {
            "id": unit.id,
            "course_id": unit.course_id,
            "name": unit.name,
            "stop_label": unit.stop_label,
            "order_number": unit.order_number,
        },
    }


@router.delete("/units/{unit_id}")
def delete_unit(
    unit_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")

    unit_name = unit.name
    db.delete(unit)
    _log_admin_action(db, current_admin, "delete_unit", unit_name)
    db.commit()
    return {"status": "success", "deleted_id": unit_id}


@router.get("/units/{unit_id}/words")
def list_admin_words(unit_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")

    words = list(
        db.scalars(
            select(Word)
            .where(Word.unit_id == unit_id)
            .order_by(Word.order_number.asc(), Word.id.asc())
        )
    )
    return {"words": [_serialize_word(w) for w in words]}


@router.post("/units/{unit_id}/words", status_code=status.HTTP_201_CREATED)
def create_word(
    unit_id: int,
    payload: WordCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")

    max_order = (
        db.scalar(select(func.max(Word.order_number)).where(Word.unit_id == unit_id)) or 0
    )
    order_number = payload.order_number if payload.order_number is not None else max_order + 1

    word = Word(
        course_id=unit.course_id,
        unit_id=unit_id,
        english=payload.english.strip(),
        turkish=payload.turkish.strip(),
        image_url=payload.image_url.strip() if payload.image_url else None,
        audio_en_url=payload.audio_en_url.strip() if payload.audio_en_url else None,
        audio_tr_url=payload.audio_tr_url.strip() if payload.audio_tr_url else None,
        order_number=order_number,
    )
    db.add(word)
    db.commit()
    db.refresh(word)
    return {"status": "success", "word": _serialize_word(word)}


@router.post("/units/{unit_id}/words/bulk", status_code=status.HTTP_201_CREATED)
def bulk_create_words(
    unit_id: int,
    payload: WordBulkCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ünite bulunamadı.")

    next_order = (
        (db.scalar(select(func.max(Word.order_number)).where(Word.unit_id == unit_id)) or 0) + 1
    )

    created_words: list[Word] = []
    skipped_lines: list[str] = []

    for raw in payload.lines_text.splitlines():
        if not raw.strip():
            continue
        parsed = _parse_bulk_line(raw)
        if parsed is None:
            skipped_lines.append(raw.strip())
            continue
        eng, tr = parsed
        word = Word(
            course_id=unit.course_id,
            unit_id=unit_id,
            english=eng,
            turkish=tr,
            order_number=next_order,
        )
        next_order += 1
        db.add(word)
        created_words.append(word)

    if not created_words:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçerli kelime satırı bulunamadı. Örnek: apple - elma",
        )

    db.commit()
    for word in created_words:
        db.refresh(word)

    return {
        "status": "success",
        "created_count": len(created_words),
        "skipped_count": len(skipped_lines),
        "skipped_lines": skipped_lines,
        "words": [_serialize_word(w) for w in created_words],
    }


@router.put("/words/{word_id}")
def update_word(
    word_id: int,
    payload: WordUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kelime bulunamadı.")

    if payload.english is not None:
        word.english = payload.english.strip()
    if payload.turkish is not None:
        word.turkish = payload.turkish.strip()
    if payload.image_url is not None:
        word.image_url = payload.image_url.strip() or None
    if payload.audio_en_url is not None:
        word.audio_en_url = payload.audio_en_url.strip() or None
    if payload.audio_tr_url is not None:
        word.audio_tr_url = payload.audio_tr_url.strip() or None
    if payload.order_number is not None:
        word.order_number = payload.order_number

    db.commit()
    db.refresh(word)
    return {"status": "success", "word": _serialize_word(word)}


@router.delete("/words/{word_id}")
def delete_word(
    word_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kelime bulunamadı.")

    word_text = f"{word.english} - {word.turkish}"
    db.delete(word)
    _log_admin_action(db, current_admin, "delete_word", word_text)
    db.commit()
    return {"status": "success", "deleted_id": word_id}


@router.get("/words/search")
def search_admin_words(
    q: str = Query(min_length=1, max_length=120),
    course_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    term = f"%{q.strip()}%"
    stmt = (
        select(Word, Course.name, Unit.name)
        .join(Course, Course.id == Word.course_id)
        .join(Unit, Unit.id == Word.unit_id)
        .where(or_(Word.english.ilike(term), Word.turkish.ilike(term)))
    )
    if course_id is not None:
        stmt = stmt.where(Word.course_id == course_id)
    stmt = stmt.order_by(Word.course_id.asc(), Word.unit_id.asc(), Word.order_number.asc()).limit(100)

    rows = db.execute(stmt).all()
    return {
        "words": [
            {
                **_serialize_word(w),
                "course_name": course_name,
                "unit_name": unit_name,
            }
            for w, course_name, unit_name in rows
        ]
    }


def _serialize_sentence(s: Sentence) -> dict[str, Any]:
    return {
        "id": s.id,
        "course_id": s.course_id,
        "unit_id": s.unit_id,
        "english": s.english,
        "turkish": s.turkish,
        "key_word": s.key_word,
        "required_words": s.required_words,
        "image_url": s.image_url,
        "audio_en_url": s.audio_en_url,
        "audio_tr_url": s.audio_tr_url,
        "order_number": s.order_number,
    }


def _resolve_sentence_meta(
    db: Session,
    course_id: int,
    english: str,
    required_words_override: Optional[str] = None,
    key_word_override: Optional[str] = None,
) -> tuple[str, Optional[str]]:
    course_words = list(
        db.scalars(select(Word.english).where(Word.course_id == course_id))
    )
    if required_words_override is not None and required_words_override.strip():
        req_tokens = [t.strip().lower() for t in required_words_override.split(",") if t.strip()]
    else:
        req_tokens = extract_required_words(english, course_words)

    if key_word_override is not None and key_word_override.strip():
        kw: Optional[str] = key_word_override.strip()
    else:
        kw = pick_default_key_word(req_tokens)

    return ",".join(req_tokens), kw


@router.get("/courses/{course_id}/sentences")
def list_admin_sentences(
    course_id: int,
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    stmt = select(Sentence).where(Sentence.course_id == course_id)
    count_stmt = select(func.count(Sentence.id)).where(Sentence.course_id == course_id)
    if q and q.strip():
        term = f"%{q.strip()}%"
        cond = or_(Sentence.english.ilike(term), Sentence.turkish.ilike(term))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total_count = int(db.scalar(count_stmt) or 0)
    stmt = stmt.order_by(Sentence.order_number.asc(), Sentence.id.asc()).offset(offset).limit(limit)
    rows = list(db.scalars(stmt))
    return {"total_count": total_count, "sentences": [_serialize_sentence(s) for s in rows]}


@router.post("/courses/{course_id}/sentences", status_code=status.HTTP_201_CREATED)
def create_sentence(
    course_id: int,
    payload: SentenceCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    if payload.unit_id is not None:
        unit = db.get(Unit, payload.unit_id)
        if unit is None or unit.course_id != course_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz ünite.")

    max_order = (
        db.scalar(select(func.max(Sentence.order_number)).where(Sentence.course_id == course_id))
        or 0
    )
    order_number = payload.order_number if payload.order_number is not None else max_order + 1
    clean_en = payload.english.strip()
    clean_tr = payload.turkish.strip()
    req_csv, kw = _resolve_sentence_meta(
        db, course_id, clean_en, payload.required_words, payload.key_word
    )

    sentence = Sentence(
        course_id=course_id,
        unit_id=payload.unit_id,
        english=clean_en,
        turkish=clean_tr,
        key_word=kw,
        required_words=req_csv,
        image_url=payload.image_url.strip() if payload.image_url else None,
        audio_en_url=payload.audio_en_url.strip() if payload.audio_en_url else None,
        audio_tr_url=payload.audio_tr_url.strip() if payload.audio_tr_url else None,
        order_number=order_number,
    )
    db.add(sentence)
    db.commit()
    db.refresh(sentence)
    return {"status": "success", "sentence": _serialize_sentence(sentence)}


@router.post("/courses/{course_id}/sentences/bulk", status_code=status.HTTP_201_CREATED)
def bulk_create_sentences(
    course_id: int,
    payload: SentenceBulkCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kurs bulunamadı.")

    if payload.unit_id is not None:
        unit = db.get(Unit, payload.unit_id)
        if unit is None or unit.course_id != course_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz ünite.")

    course_words = list(db.scalars(select(Word.english).where(Word.course_id == course_id)))
    next_order = (
        db.scalar(select(func.max(Sentence.order_number)).where(Sentence.course_id == course_id))
        or 0
    ) + 1

    created: list[Sentence] = []
    skipped_lines: list[str] = []

    for raw in payload.lines_text.splitlines():
        if not raw.strip():
            continue
        parsed = _parse_bulk_line(raw)
        if parsed is None:
            skipped_lines.append(raw.strip())
            continue
        eng, tr = parsed
        req_tokens = extract_required_words(eng, course_words)
        kw = pick_default_key_word(req_tokens)
        row = Sentence(
            course_id=course_id,
            unit_id=payload.unit_id,
            english=eng,
            turkish=tr,
            key_word=kw,
            required_words=",".join(req_tokens),
            order_number=next_order,
        )
        next_order += 1
        db.add(row)
        created.append(row)

    if not created:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçerli cümle satırı bulunamadı. Örnek: I want water. - Su istiyorum.",
        )

    db.commit()
    for s in created:
        db.refresh(s)

    return {
        "status": "success",
        "created_count": len(created),
        "skipped_count": len(skipped_lines),
        "skipped_lines": skipped_lines,
        "sentences": [_serialize_sentence(s) for s in created],
    }


@router.put("/sentences/{sentence_id}")
def update_sentence(
    sentence_id: int,
    payload: SentenceUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sentence = db.get(Sentence, sentence_id)
    if sentence is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cümle bulunamadı.")

    en_changed = False
    if payload.english is not None:
        sentence.english = payload.english.strip()
        en_changed = True
    if payload.turkish is not None:
        sentence.turkish = payload.turkish.strip()
    if payload.unit_id is not None:
        unit = db.get(Unit, payload.unit_id)
        if unit is None or unit.course_id != sentence.course_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz ünite.")
        sentence.unit_id = payload.unit_id
    if payload.image_url is not None:
        sentence.image_url = payload.image_url.strip() or None
    if payload.audio_en_url is not None:
        sentence.audio_en_url = payload.audio_en_url.strip() or None
    if payload.audio_tr_url is not None:
        sentence.audio_tr_url = payload.audio_tr_url.strip() or None
    if payload.order_number is not None:
        sentence.order_number = payload.order_number

    if payload.required_words is not None:
        cleaned_req = [t.strip().lower() for t in payload.required_words.split(",") if t.strip()]
        if cleaned_req:
            sentence.required_words = ",".join(cleaned_req)
        else:
            course_words = list(
                db.scalars(select(Word.english).where(Word.course_id == sentence.course_id))
            )
            sentence.required_words = ",".join(extract_required_words(sentence.english, course_words))
    elif en_changed:
        course_words = list(
            db.scalars(select(Word.english).where(Word.course_id == sentence.course_id))
        )
        sentence.required_words = ",".join(extract_required_words(sentence.english, course_words))

    if payload.key_word is not None:
        sentence.key_word = payload.key_word.strip() or None

    db.commit()
    db.refresh(sentence)
    return {"status": "success", "sentence": _serialize_sentence(sentence)}


@router.delete("/sentences/{sentence_id}")
def delete_sentence(
    sentence_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sentence = db.get(Sentence, sentence_id)
    if sentence is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cümle bulunamadı.")

    text_label = sentence.english[:120]
    db.delete(sentence)
    _log_admin_action(db, current_admin, "delete_sentence", text_label)
    db.commit()
    return {"status": "success", "deleted_id": sentence_id}


@router.post("/messages/send", status_code=status.HTTP_201_CREATED)
def admin_send_message(
    payload: AdminMessageSendRequest,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.recipient_id is not None:
        recipient = db.get(User, payload.recipient_id)
        if recipient is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Alıcı kullanıcı bulunamadı."
            )
        targets = [recipient]
    else:
        stmt = select(User).where(User.approval_status == "approved")
        if payload.role_filter and payload.role_filter != "all":
            stmt = stmt.where(User.role == payload.role_filter)
        targets = list(db.scalars(stmt))

    if not targets:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mesaj gönderilecek hedef kullanıcı bulunamadı.",
        )

    clean_subject = payload.subject.strip()
    clean_body = payload.body.strip()
    clean_type = payload.message_type.strip() or "announcement"

    for recipient in targets:
        db.add(
            Message(
                sender_id=current_admin.id,
                recipient_id=recipient.id,
                subject=clean_subject,
                body=clean_body,
                message_type=clean_type,
            )
        )

    db.commit()
    return {"status": "success", "sent_count": len(targets)}


def _build_backup_payload(db: Session) -> dict[str, Any]:
    settings_rows = list(db.scalars(select(SystemSetting)))
    users = list(db.scalars(select(User).order_by(User.id.asc())))
    courses = list(db.scalars(select(Course).order_by(Course.order_number.asc(), Course.id.asc())))
    units = list(db.scalars(select(Unit).order_by(Unit.course_id.asc(), Unit.order_number.asc())))
    words = list(db.scalars(select(Word).order_by(Word.unit_id.asc(), Word.order_number.asc())))
    sentences = list(db.scalars(select(Sentence).order_by(Sentence.course_id.asc(), Sentence.order_number.asc())))
    course_progress = list(db.scalars(select(UserCourseProgress)))
    word_progress = list(db.scalars(select(UserWordProgress)))
    messages = list(db.scalars(select(Message).order_by(Message.id.asc())))

    return {
        "exported_at": utcnow().isoformat(),
        "version": "v3",
        "system_settings": [
            {
                "key": s.key,
                "value": s.value,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }
            for s in settings_rows
        ],
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role,
                "approval_status": u.approval_status,
                "teacher_code": u.teacher_code,
                "assigned_teacher_id": u.assigned_teacher_id,
                "active_course_id": u.active_course_id,
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "last_login": u.last_login.isoformat() if u.last_login else None,
                "approved_at": u.approved_at.isoformat() if u.approved_at else None,
                "approved_by": u.approved_by,
            }
            for u in users
        ],
        "courses": [
            {
                "id": c.id,
                "name": c.name,
                "slug": c.slug,
                "level": c.level,
                "description": c.description,
                "order_number": c.order_number,
                "lock_units": c.lock_units,
                "is_published": c.is_published,
            }
            for c in courses
        ],
        "units": [
            {
                "id": u.id,
                "course_id": u.course_id,
                "name": u.name,
                "stop_label": u.stop_label,
                "order_number": u.order_number,
            }
            for u in units
        ],
        "words": [_serialize_word(w) for w in words],
        "sentences": [_serialize_sentence(s) for s in sentences],
        "user_course_progress": [
            {
                "user_id": cp.user_id,
                "course_id": cp.course_id,
                "current_step": cp.current_step,
                "max_open_unit_order": cp.max_open_unit_order,
                "last_activity": cp.last_activity.isoformat() if cp.last_activity else None,
            }
            for cp in course_progress
        ],
        "user_word_progress": [
            {
                "user_id": wp.user_id,
                "word_id": wp.word_id,
                "repetition_count": wp.repetition_count,
                "next_review_step": wp.next_review_step,
                "first_learned_at": wp.first_learned_at.isoformat() if wp.first_learned_at else None,
                "last_updated": wp.last_updated.isoformat() if wp.last_updated else None,
            }
            for wp in word_progress
        ],
        "messages": [
            {
                "id": m.id,
                "sender_id": m.sender_id,
                "recipient_id": m.recipient_id,
                "subject": m.subject,
                "body": m.body,
                "message_type": m.message_type,
                "sent_at": m.sent_at.isoformat() if m.sent_at else None,
                "read_at": m.read_at.isoformat() if m.read_at else None,
            }
            for m in messages
        ],
    }


def _parse_dt(val: Any) -> datetime:
    if isinstance(val, str) and val:
        try:
            dt = datetime.fromisoformat(val)
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        except ValueError:
            pass
    return utcnow()


def _apply_merge_restore(db: Session, data: dict[str, Any]) -> dict[str, int]:
    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz yedek JSON formatı.",
        )

    counts = {
        "added_settings": 0,
        "added_courses": 0,
        "added_units": 0,
        "added_words": 0,
        "added_sentences": 0,
        "added_course_progress": 0,
        "added_word_progress": 0,
    }

    for item in data.get("system_settings", []) or []:
        key = str(item.get("key") or "").strip()
        if key and db.get(SystemSetting, key) is None:
            db.add(SystemSetting(key=key, value=str(item.get("value") or "")))
            counts["added_settings"] += 1

    course_id_map: dict[int, int] = {}
    for c in data.get("courses", []) or []:
        slug = str(c.get("slug") or "").strip()
        name = str(c.get("name") or "").strip()
        if not slug or not name:
            continue
        existing = db.scalar(select(Course).where(Course.slug == slug))
        if existing is None:
            existing = Course(
                name=name,
                slug=slug,
                level=str(c.get("level") or "A1"),
                description=str(c.get("description") or ""),
                order_number=int(c.get("order_number") or 1),
                lock_units=bool(c.get("lock_units", True)),
                is_published=bool(c.get("is_published", True)),
            )
            db.add(existing)
            db.flush()
            counts["added_courses"] += 1
        if c.get("id") is not None:
            course_id_map[int(c["id"])] = existing.id

    unit_id_map: dict[int, int] = {}
    for u in data.get("units", []) or []:
        old_cid = u.get("course_id")
        if old_cid is None:
            continue
        target_cid = course_id_map.get(int(old_cid), int(old_cid))
        if db.get(Course, target_cid) is None:
            continue
        uname = str(u.get("name") or "").strip()
        if not uname:
            continue
        existing = db.scalar(
            select(Unit).where(Unit.course_id == target_cid, Unit.name == uname)
        )
        if existing is None:
            desired_order = int(u.get("order_number") or 1)
            order_taken = db.scalar(
                select(Unit.id).where(Unit.course_id == target_cid, Unit.order_number == desired_order)
            )
            if order_taken is not None:
                max_order = (
                    db.scalar(select(func.max(Unit.order_number)).where(Unit.course_id == target_cid))
                    or 0
                )
                desired_order = int(max_order) + 1
            existing = Unit(
                course_id=target_cid,
                name=uname,
                stop_label=str(u.get("stop_label") or uname),
                order_number=desired_order,
            )
            db.add(existing)
            db.flush()
            counts["added_units"] += 1
        if u.get("id") is not None:
            unit_id_map[int(u["id"])] = existing.id

    word_id_map: dict[int, int] = {}
    for w in data.get("words", []) or []:
        old_uid = w.get("unit_id")
        if old_uid is None:
            continue
        target_uid = unit_id_map.get(int(old_uid), int(old_uid))
        unit_obj = db.get(Unit, target_uid)
        if unit_obj is None:
            continue
        eng = str(w.get("english") or "").strip()
        tr = str(w.get("turkish") or "").strip()
        if not eng or not tr:
            continue
        existing = db.scalar(
            select(Word).where(Word.unit_id == target_uid, Word.english == eng)
        )
        if existing is None:
            existing = Word(
                course_id=unit_obj.course_id,
                unit_id=target_uid,
                english=eng,
                turkish=tr,
                image_url=w.get("image_url"),
                audio_en_url=w.get("audio_en_url"),
                audio_tr_url=w.get("audio_tr_url"),
                order_number=int(w.get("order_number") or 1),
            )
            db.add(existing)
            db.flush()
            counts["added_words"] += 1
        if w.get("id") is not None:
            word_id_map[int(w["id"])] = existing.id

    for s in data.get("sentences", []) or []:
        old_cid = s.get("course_id")
        if old_cid is None:
            continue
        target_cid = course_id_map.get(int(old_cid), int(old_cid))
        if db.get(Course, target_cid) is None:
            continue
        old_uid = s.get("unit_id")
        target_uid = unit_id_map.get(int(old_uid), int(old_uid)) if old_uid is not None else None
        if target_uid is not None and db.get(Unit, target_uid) is None:
            target_uid = None
        eng = str(s.get("english") or "").strip()
        tr = str(s.get("turkish") or "").strip()
        if not eng or not tr:
            continue
        existing = db.scalar(
            select(Sentence).where(Sentence.course_id == target_cid, Sentence.english == eng)
        )
        if existing is None:
            db.add(
                Sentence(
                    course_id=target_cid,
                    unit_id=target_uid,
                    english=eng,
                    turkish=tr,
                    key_word=s.get("key_word"),
                    required_words=str(s.get("required_words") or ""),
                    image_url=s.get("image_url"),
                    audio_en_url=s.get("audio_en_url"),
                    audio_tr_url=s.get("audio_tr_url"),
                    order_number=int(s.get("order_number") or 1),
                )
            )
            counts["added_sentences"] += 1

    user_id_map: dict[int, int] = {}
    for bu in data.get("users", []) or []:
        uname = str(bu.get("username") or "").strip()
        if not uname or bu.get("id") is None:
            continue
        existing_user = db.scalar(select(User).where(User.username == uname))
        if existing_user is not None:
            user_id_map[int(bu["id"])] = existing_user.id

    for cp in data.get("user_course_progress", []) or []:
        old_uid = cp.get("user_id")
        old_cid = cp.get("course_id")
        if old_uid is None or old_cid is None:
            continue
        uid = user_id_map.get(int(old_uid))
        cid = course_id_map.get(int(old_cid), int(old_cid))
        if uid is None or db.get(Course, cid) is None:
            continue
        if db.get(UserCourseProgress, (uid, cid)) is None:
            db.add(
                UserCourseProgress(
                    user_id=uid,
                    course_id=cid,
                    current_step=int(cp.get("current_step") or 1),
                    max_open_unit_order=int(cp.get("max_open_unit_order") or 1),
                    last_activity=_parse_dt(cp.get("last_activity")),
                )
            )
            counts["added_course_progress"] += 1

    for wp in data.get("user_word_progress", []) or []:
        old_uid = wp.get("user_id")
        old_wid = wp.get("word_id")
        if old_uid is None or old_wid is None:
            continue
        uid = user_id_map.get(int(old_uid))
        wid = word_id_map.get(int(old_wid), int(old_wid))
        if uid is None or db.get(Word, wid) is None:
            continue
        if db.get(UserWordProgress, (uid, wid)) is None:
            db.add(
                UserWordProgress(
                    user_id=uid,
                    word_id=wid,
                    repetition_count=int(wp.get("repetition_count") or 0),
                    next_review_step=int(wp.get("next_review_step") or 0),
                    first_learned_at=_parse_dt(wp.get("first_learned_at")),
                    last_updated=_parse_dt(wp.get("last_updated")),
                )
            )
            counts["added_word_progress"] += 1

    db.flush()
    return counts


@router.get("/backup/download")
def download_json_backup(db: Session = Depends(get_db)) -> Response:
    payload = _build_backup_payload(db)
    content = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        content=content,
        media_type="application/json; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="englishbus_v3_backup.json"'
        },
    )


@router.post("/backup/create", status_code=status.HTTP_201_CREATED)
def create_server_backup(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    payload = _build_backup_payload(db)
    content = json.dumps(payload, ensure_ascii=False, indent=2)
    stamp = utcnow().strftime("%Y%m%d_%H%M%S")
    rand = secrets.token_hex(2)
    filename = f"backup_{stamp}_{rand}.json"
    filepath = _backups_dir() / filename
    filepath.write_text(content, encoding="utf-8")

    row = BackupLog(
        filename=filename,
        file_size_bytes=filepath.stat().st_size,
        user_count=len(payload["users"]),
        created_by=current_admin.id,
    )
    db.add(row)
    _log_admin_action(
        db,
        current_admin,
        "create_backup",
        filename,
        f"users={row.user_count}, bytes={row.file_size_bytes}",
    )
    db.commit()
    db.refresh(row)

    return {
        "status": "success",
        "backup": {
            "id": row.id,
            "filename": row.filename,
            "file_size_bytes": row.file_size_bytes,
            "user_count": row.user_count,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "restored_at": None,
            "exists": True,
        },
    }


@router.get("/backup/list")
def list_server_backups(db: Session = Depends(get_db)) -> dict[str, Any]:
    bdir = _backups_dir()
    rows = list(db.scalars(select(BackupLog).order_by(BackupLog.created_at.desc(), BackupLog.id.desc())))
    return {
        "backups": [
            {
                "id": r.id,
                "filename": Path(r.filename).name,
                "file_size_bytes": r.file_size_bytes,
                "user_count": r.user_count,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "restored_at": r.restored_at.isoformat() if r.restored_at else None,
                "exists": (bdir / Path(r.filename).name).exists(),
            }
            for r in rows
        ]
    }


@router.get("/backup/{backup_id}/preview")
def preview_server_backup(backup_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(BackupLog, backup_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek kaydı bulunamadı.")
    filepath = _backups_dir() / Path(row.filename).name
    if not filepath.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek dosyası diskte yok.")

    data = json.loads(filepath.read_text(encoding="utf-8"))
    return {
        "id": row.id,
        "filename": Path(row.filename).name,
        "exported_at": data.get("exported_at"),
        "users_count": len(data.get("users", [])),
        "courses_count": len(data.get("courses", [])),
        "units_count": len(data.get("units", [])),
        "words_count": len(data.get("words", [])),
        "sentences_count": len(data.get("sentences", [])),
        "progress_count": len(data.get("user_word_progress", [])),
        "sample_users": [u.get("username") for u in (data.get("users", []) or [])[:10]],
    }


@router.get("/backup/{backup_id}/download")
def download_server_backup(backup_id: int, db: Session = Depends(get_db)) -> Response:
    row = db.get(BackupLog, backup_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek kaydı bulunamadı.")
    safe_name = Path(row.filename).name
    filepath = _backups_dir() / safe_name
    if not filepath.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek dosyası diskte yok.")

    return Response(
        content=filepath.read_text(encoding="utf-8"),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@router.post("/backup/{backup_id}/restore")
def restore_server_backup(
    backup_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(BackupLog, backup_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek kaydı bulunamadı.")
    safe_name = Path(row.filename).name
    filepath = _backups_dir() / safe_name
    if not filepath.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek dosyası diskte yok.")

    data = json.loads(filepath.read_text(encoding="utf-8"))
    summary = _apply_merge_restore(db, data)
    row.restored_at = utcnow()
    _log_admin_action(
        db,
        current_admin,
        "restore_backup",
        safe_name,
        json.dumps(summary),
    )
    db.commit()
    return {"status": "success", "summary": summary}


@router.post("/backup/restore-upload")
def restore_uploaded_backup(
    payload: BackupRestoreUploadRequest,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    summary = _apply_merge_restore(db, payload.backup_data)
    _log_admin_action(
        db,
        current_admin,
        "restore_upload",
        "uploaded_json",
        json.dumps(summary),
    )
    db.commit()
    return {"status": "success", "summary": summary}


@router.delete("/backup/{backup_id}")
def delete_server_backup(
    backup_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.get(BackupLog, backup_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Yedek kaydı bulunamadı.")
    safe_name = Path(row.filename).name
    filepath = _backups_dir() / safe_name
    if filepath.exists():
        filepath.unlink()
    db.delete(row)
    _log_admin_action(db, current_admin, "delete_backup", safe_name)
    db.commit()
    return {"status": "success", "deleted_id": backup_id}


@router.get("/logs")
def get_admin_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(AdminLog).order_by(AdminLog.created_at.desc(), AdminLog.id.desc()).limit(limit)
        )
    )
    return {
        "logs": [
            {
                "id": r.id,
                "admin_id": r.admin_id,
                "admin_username": r.admin_username,
                "action": r.action,
                "target_name": r.target_name,
                "details": r.details,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


ALLOWED_DB_TABLES = {
    "users": User,
    "courses": Course,
    "units": Unit,
    "words": Word,
    "sentences": Sentence,
    "user_course_progress": UserCourseProgress,
    "user_word_progress": UserWordProgress,
    "translation_cache": TranslationCache,
    "messages": Message,
    "system_settings": SystemSetting,
    "admin_logs": AdminLog,
    "backup_logs": BackupLog,
    "teacher_notes": TeacherNote,
    "student_goals": StudentGoal,
}


@router.get("/db/tables")
def list_db_tables(db: Session = Depends(get_db)) -> dict[str, Any]:
    tables: list[dict[str, Any]] = []
    for name, model in ALLOWED_DB_TABLES.items():
        cnt = int(db.scalar(select(func.count()).select_from(model)) or 0)
        tables.append({"name": name, "row_count": cnt})
    return {"tables": tables}


@router.get("/db/tables/{table_name}")
def read_db_table_rows(
    table_name: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    model = ALLOWED_DB_TABLES.get(table_name)
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tablo bulunamadı.")

    col_names = [c.name for c in model.__table__.columns if not (table_name == "users" and c.name == "password_hash")]
    col_exprs = [getattr(model, c) for c in col_names]
    rows = db.execute(select(*col_exprs).limit(limit)).all()

    serialized: list[dict[str, Any]] = []
    for row in rows:
        item: dict[str, Any] = {}
        for idx, col in enumerate(col_names):
            val = row[idx]
            item[col] = val.isoformat() if isinstance(val, datetime) else val
        serialized.append(item)

    return {
        "table": table_name,
        "columns": col_names,
        "rows": serialized,
    }
