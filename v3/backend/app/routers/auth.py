from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.entities import Course, SystemSetting, User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserMeResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_system_setting(db: Session, key: str, default: str = "") -> str:
    setting = db.get(SystemSetting, key)
    if setting is None:
        return default
    return setting.value


def _to_user_me(user: User) -> UserMeResponse:
    return UserMeResponse(
        id=user.id,
        username=user.username,
        role=user.role,
        approval_status=user.approval_status,
        teacher_code=user.teacher_code,
        assigned_teacher_id=user.assigned_teacher_id,
        active_course_id=user.active_course_id,
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    clean_username = payload.username.strip()
    if len(clean_username) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kullanıcı adı en az 3 karakter olmalıdır.",
        )

    existing = db.scalar(select(User).where(User.username == clean_username))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu kullanıcı adı zaten alınmış.",
        )

    assigned_teacher_id = None
    if payload.teacher_code:
        code = payload.teacher_code.strip().upper()
        teacher = db.scalar(
            select(User).where(
                User.teacher_code == code,
                User.role == "teacher",
                User.approval_status == "approved",
            )
        )
        if teacher is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geçersiz veya onaylanmamış öğretmen kodu.",
            )
        assigned_teacher_id = teacher.id

    first_course_id = db.scalar(
        select(Course.id).where(Course.is_published.is_(True)).order_by(Course.order_number.asc()).limit(1)
    )

    require_student_approval = (
        get_system_setting(db, "require_student_approval", "false").lower() == "true"
    )
    needs_approval = payload.role == "teacher" or (
        payload.role == "student" and require_student_approval
    )
    approval_status = "pending_approval" if needs_approval else "approved"
    user = User(
        username=clean_username,
        password_hash=hash_password(payload.password),
        role=payload.role,
        approval_status=approval_status,
        assigned_teacher_id=assigned_teacher_id,
        active_course_id=first_course_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if needs_approval:
        msg = (
            "Öğretmen hesabınız oluşturuldu. Admin onayı bekleniyor."
            if payload.role == "teacher"
            else "Öğrenci hesabınız oluşturuldu. Admin onayı bekleniyor."
        )
        return {
            "status": "success",
            "message": msg,
            "requires_approval": True,
            "assigned_teacher": assigned_teacher_id is not None,
            "user": _to_user_me(user).model_dump(),
        }

    return {
        "status": "success",
        "message": "Kayıt başarılı! Giriş yapabilirsiniz.",
        "requires_approval": False,
        "assigned_teacher": assigned_teacher_id is not None,
        "user": _to_user_me(user).model_dump(),
    }


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    clean_username = payload.username.strip()
    user = db.scalar(select(User).where(User.username == clean_username))

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı.",
        )

    maintenance_mode = get_system_setting(db, "maintenance_mode", "false").lower() == "true"
    if maintenance_mode and user.role != "admin":
        maintenance_msg = get_system_setting(
            db,
            "maintenance_message",
            "Sistem şu anda bakım modundadır. Lütfen daha sonra tekrar deneyin.",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=maintenance_msg,
        )

    if user.approval_status == "pending_approval":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hesabınız henüz onaylanmadı. Admin onayı bekleniyor.",
        )

    if user.approval_status == "rejected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hesabınız yönetici tarafından reddedildi.",
        )

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id, username=user.username, role=user.role)
    return AuthResponse(
        status="success",
        access_token=token,
        user=_to_user_me(user),
    )


@router.get("/me", response_model=UserMeResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserMeResponse:
    return _to_user_me(current_user)
