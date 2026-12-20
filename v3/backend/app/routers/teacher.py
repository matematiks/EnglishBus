from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import (
    Message,
    StudentGoal,
    TeacherNote,
    User,
    UserCourseProgress,
    UserWordProgress,
    Word,
)
from app.schemas.admin import (
    StudentGoalCreateRequest,
    TeacherMessageSendRequest,
    TeacherNoteCreateRequest,
)

router = APIRouter(
    prefix="/api/teacher",
    tags=["teacher"],
    dependencies=[Depends(require_roles("teacher", "admin"))],
)


def _normalize_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _calc_activity(
    user: User,
    now: datetime,
    latest_study_dt: Optional[datetime] = None,
) -> tuple[int, str]:
    login_or_created = _normalize_utc(user.last_login) or _normalize_utc(user.created_at)
    study_dt = _normalize_utc(latest_study_dt)
    candidates = [dt for dt in (login_or_created, study_dt) if dt is not None]
    ref = max(candidates) if candidates else now
    days = max(0, (now - ref).days)
    if days < 3:
        return days, "active"
    if days <= 6:
        return days, "inactive"
    return days, "risk"


def _get_scoped_student(db: Session, current_user: User, student_id: int) -> User:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Öğrenci bulunamadı.")
    if current_user.role != "admin" and student.assigned_teacher_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu öğrenci size atanmamış.",
        )
    return student


def _scoped_students_query(current_user: User):
    stmt = select(User).where(User.role == "student").order_by(User.id.asc())
    if current_user.role != "admin":
        stmt = stmt.where(User.assigned_teacher_id == current_user.id)
    return stmt


@router.get("/students")
def list_teacher_students(
    status_filter: Optional[str] = Query(default="all", alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    all_students = list(db.scalars(_scoped_students_query(current_user)))
    student_ids = [s.id for s in all_students]

    learned_map: dict[int, int] = {}
    mastered_map: dict[int, int] = {}
    step_map: dict[int, int] = {}
    latest_study_map: dict[int, Optional[datetime]] = {}

    if student_ids:
        learned_rows = db.execute(
            select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
            .where(
                UserWordProgress.user_id.in_(student_ids),
                UserWordProgress.repetition_count >= 1,
            )
            .group_by(UserWordProgress.user_id)
        ).all()
        mastered_rows = db.execute(
            select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
            .where(
                UserWordProgress.user_id.in_(student_ids),
                UserWordProgress.repetition_count >= 8,
            )
            .group_by(UserWordProgress.user_id)
        ).all()
        step_rows = db.execute(
            select(UserCourseProgress.user_id, func.max(UserCourseProgress.current_step))
            .where(UserCourseProgress.user_id.in_(student_ids))
            .group_by(UserCourseProgress.user_id)
        ).all()
        latest_word_rows = db.execute(
            select(UserWordProgress.user_id, func.max(UserWordProgress.last_updated))
            .where(UserWordProgress.user_id.in_(student_ids))
            .group_by(UserWordProgress.user_id)
        ).all()
        latest_course_rows = db.execute(
            select(UserCourseProgress.user_id, func.max(UserCourseProgress.last_activity))
            .where(UserCourseProgress.user_id.in_(student_ids))
            .group_by(UserCourseProgress.user_id)
        ).all()
        learned_map = {uid: count for uid, count in learned_rows}
        mastered_map = {uid: count for uid, count in mastered_rows}
        step_map = {uid: (step or 1) for uid, step in step_rows}
        for uid, dt in list(latest_word_rows) + list(latest_course_rows):
            norm = _normalize_utc(dt)
            if norm is not None:
                prev = latest_study_map.get(uid)
                if prev is None or norm > prev:
                    latest_study_map[uid] = norm

    now = datetime.now(timezone.utc)
    summary = {"total": len(all_students), "active": 0, "inactive": 0, "risk": 0}
    enriched: list[dict[str, Any]] = []

    search_term = search.strip().lower() if search and search.strip() else None

    for s in all_students:
        days_inactive, activity_status = _calc_activity(s, now, latest_study_dt=latest_study_map.get(s.id))
        summary[activity_status] += 1

        if status_filter and status_filter != "all" and activity_status != status_filter:
            continue
        if search_term and search_term not in s.username.lower():
            continue

        enriched.append(
            {
                "id": s.id,
                "username": s.username,
                "approval_status": s.approval_status,
                "active_course_id": s.active_course_id,
                "last_login": s.last_login.isoformat() if s.last_login else None,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "words_learned": learned_map.get(s.id, 0),
                "mastered_words": mastered_map.get(s.id, 0),
                "current_step": step_map.get(s.id, 1),
                "days_inactive": days_inactive,
                "activity_status": activity_status,
            }
        )

    return {
        "teacher_code": current_user.teacher_code,
        "summary": summary,
        "students": enriched,
    }


@router.get("/weekly-trend")
def get_weekly_trend(
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    students = list(db.scalars(_scoped_students_query(current_user)))
    student_ids = [s.id for s in students]

    now = datetime.now(timezone.utc).date()
    days = [now - timedelta(days=offset) for offset in range(6, -1, -1)]
    day_names_tr = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
    labels = [f"{d.strftime('%d.%m')} ({day_names_tr[d.weekday()]})" for d in days]
    day_active: dict[str, set[int]] = {d.isoformat(): set() for d in days}

    if student_ids:
        since_dt = datetime.combine(days[0], datetime.min.time(), tzinfo=timezone.utc)
        rows = db.execute(
            select(UserWordProgress.user_id, UserWordProgress.last_updated).where(
                UserWordProgress.user_id.in_(student_ids),
                UserWordProgress.last_updated >= since_dt,
            )
        ).all()
        for uid, updated_dt in rows:
            norm = _normalize_utc(updated_dt)
            if norm is None:
                continue
            key = norm.date().isoformat()
            if key in day_active:
                day_active[key].add(uid)

    data = [len(day_active[d.isoformat()]) for d in days]
    return {"labels": labels, "data": data}


@router.get("/leaderboard")
def get_teacher_leaderboard(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    students = list(db.scalars(_scoped_students_query(current_user)))
    student_ids = [s.id for s in students]

    learned_map: dict[int, int] = {}
    mastered_map: dict[int, int] = {}
    if student_ids:
        learned_rows = db.execute(
            select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
            .where(
                UserWordProgress.user_id.in_(student_ids),
                UserWordProgress.repetition_count >= 1,
            )
            .group_by(UserWordProgress.user_id)
        ).all()
        mastered_rows = db.execute(
            select(UserWordProgress.user_id, func.count(UserWordProgress.word_id))
            .where(
                UserWordProgress.user_id.in_(student_ids),
                UserWordProgress.repetition_count >= 8,
            )
            .group_by(UserWordProgress.user_id)
        ).all()
        learned_map = {uid: count for uid, count in learned_rows}
        mastered_map = {uid: count for uid, count in mastered_rows}

    ranked = sorted(
        students,
        key=lambda s: (learned_map.get(s.id, 0), mastered_map.get(s.id, 0), -s.id),
        reverse=True,
    )[:limit]

    return {
        "leaderboard": [
            {
                "rank": idx,
                "id": s.id,
                "username": s.username,
                "words_learned": learned_map.get(s.id, 0),
                "mastered_words": mastered_map.get(s.id, 0),
            }
            for idx, s in enumerate(ranked, start=1)
        ]
    }


@router.get("/students/{student_id}")
def get_student_detail(
    student_id: int,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    student = _get_scoped_student(db, current_user, student_id)
    now = datetime.now(timezone.utc)
    latest_word_dt = db.scalar(
        select(func.max(UserWordProgress.last_updated)).where(UserWordProgress.user_id == student.id)
    )
    latest_course_dt = db.scalar(
        select(func.max(UserCourseProgress.last_activity)).where(UserCourseProgress.user_id == student.id)
    )
    study_candidates = [
        dt for dt in (_normalize_utc(latest_word_dt), _normalize_utc(latest_course_dt)) if dt is not None
    ]
    latest_study_dt = max(study_candidates) if study_candidates else None
    days_inactive, activity_status = _calc_activity(student, now, latest_study_dt=latest_study_dt)

    all_progress = list(
        db.scalars(
            select(UserWordProgress).where(UserWordProgress.user_id == student.id)
        )
    )
    new_seen = sum(1 for p in all_progress if 1 <= p.repetition_count <= 4)
    mid_level = sum(1 for p in all_progress if 5 <= p.repetition_count <= 7)
    mastered = sum(1 for p in all_progress if p.repetition_count >= 8)

    recent_rows = db.execute(
        select(UserWordProgress, Word.english, Word.turkish)
        .join(Word, Word.id == UserWordProgress.word_id)
        .where(UserWordProgress.user_id == student.id)
        .order_by(UserWordProgress.last_updated.desc())
        .limit(10)
    ).all()

    notes = list(
        db.scalars(
            select(TeacherNote)
            .where(TeacherNote.student_id == student.id)
            .order_by(TeacherNote.created_at.desc(), TeacherNote.id.desc())
        )
    )
    goals = list(
        db.scalars(
            select(StudentGoal)
            .where(StudentGoal.student_id == student.id)
            .order_by(StudentGoal.created_at.desc(), StudentGoal.id.desc())
        )
    )

    max_step = (
        db.scalar(
            select(func.max(UserCourseProgress.current_step)).where(
                UserCourseProgress.user_id == student.id
            )
        )
        or 1
    )

    return {
        "student": {
            "id": student.id,
            "username": student.username,
            "last_login": student.last_login.isoformat() if student.last_login else None,
            "days_inactive": days_inactive,
            "activity_status": activity_status,
            "current_step": max_step,
            "words_learned": new_seen + mid_level + mastered,
            "repetition_breakdown": {
                "new_seen": new_seen,
                "mid_level": mid_level,
                "mastered": mastered,
            },
        },
        "recent_words": [
            {
                "word_id": wp.word_id,
                "english": eng,
                "turkish": tr,
                "repetition_count": wp.repetition_count,
                "next_review_step": wp.next_review_step,
                "last_updated": wp.last_updated.isoformat() if wp.last_updated else None,
            }
            for wp, eng, tr in recent_rows
        ],
        "notes": [
            {
                "id": n.id,
                "teacher_id": n.teacher_id,
                "student_id": n.student_id,
                "note": n.note,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notes
        ],
        "goals": [
            {
                "id": g.id,
                "teacher_id": g.teacher_id,
                "student_id": g.student_id,
                "title": g.title,
                "target_words": g.target_words,
                "deadline": g.deadline,
                "is_completed": g.is_completed,
                "created_at": g.created_at.isoformat() if g.created_at else None,
            }
            for g in goals
        ],
    }


@router.post("/notes", status_code=status.HTTP_201_CREATED)
def create_teacher_note(
    payload: TeacherNoteCreateRequest,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    student = _get_scoped_student(db, current_user, payload.student_id)
    note = TeacherNote(
        teacher_id=current_user.id,
        student_id=student.id,
        note=payload.note.strip(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {
        "status": "success",
        "note": {
            "id": note.id,
            "teacher_id": note.teacher_id,
            "student_id": note.student_id,
            "note": note.note,
            "created_at": note.created_at.isoformat() if note.created_at else None,
        },
    }


@router.delete("/notes/{note_id}")
def delete_teacher_note(
    note_id: int,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    note = db.get(TeacherNote, note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not bulunamadı.")
    _get_scoped_student(db, current_user, note.student_id)
    db.delete(note)
    db.commit()
    return {"status": "success", "deleted_id": note_id}


@router.post("/goals", status_code=status.HTTP_201_CREATED)
def create_student_goal(
    payload: StudentGoalCreateRequest,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    student = _get_scoped_student(db, current_user, payload.student_id)
    goal = StudentGoal(
        teacher_id=current_user.id,
        student_id=student.id,
        title=payload.title.strip(),
        target_words=payload.target_words,
        deadline=payload.deadline.strip() if payload.deadline else None,
        is_completed=False,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {
        "status": "success",
        "goal": {
            "id": goal.id,
            "teacher_id": goal.teacher_id,
            "student_id": goal.student_id,
            "title": goal.title,
            "target_words": goal.target_words,
            "deadline": goal.deadline,
            "is_completed": goal.is_completed,
            "created_at": goal.created_at.isoformat() if goal.created_at else None,
        },
    }


@router.patch("/goals/{goal_id}/toggle")
def toggle_student_goal(
    goal_id: int,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    goal = db.get(StudentGoal, goal_id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hedef bulunamadı.")
    _get_scoped_student(db, current_user, goal.student_id)
    goal.is_completed = not goal.is_completed
    db.commit()
    db.refresh(goal)
    return {
        "status": "success",
        "goal": {
            "id": goal.id,
            "is_completed": goal.is_completed,
        },
    }


@router.delete("/goals/{goal_id}")
def delete_student_goal(
    goal_id: int,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    goal = db.get(StudentGoal, goal_id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hedef bulunamadı.")
    _get_scoped_student(db, current_user, goal.student_id)
    db.delete(goal)
    db.commit()
    return {"status": "success", "deleted_id": goal_id}


@router.post("/messages/send", status_code=status.HTTP_201_CREATED)
def teacher_send_message(
    payload: TeacherMessageSendRequest,
    current_user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.recipient_id is not None:
        recipient = db.get(User, payload.recipient_id)
        if recipient is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Öğrenci bulunamadı."
            )
        if current_user.role != "admin" and recipient.assigned_teacher_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu öğrenci size atanmamış.",
            )
        targets = [recipient]
    else:
        stmt = select(User).where(User.role == "student")
        if current_user.role != "admin":
            stmt = stmt.where(User.assigned_teacher_id == current_user.id)
        targets = list(db.scalars(stmt))

    if not targets:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mesaj gönderilecek atanmış öğrenci bulunamadı.",
        )

    clean_subject = payload.subject.strip()
    clean_body = payload.body.strip()

    for student in targets:
        db.add(
            Message(
                sender_id=current_user.id,
                recipient_id=student.id,
                subject=clean_subject,
                body=clean_body,
                message_type="teacher_note",
            )
        )

    db.commit()
    return {"status": "success", "sent_count": len(targets)}
