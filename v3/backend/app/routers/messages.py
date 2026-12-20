from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Message, User, utcnow

router = APIRouter(
    prefix="/api/messages",
    tags=["messages"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/inbox")
def get_inbox(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = db.execute(
        select(Message, User.username)
        .outerjoin(User, User.id == Message.sender_id)
        .where(Message.recipient_id == current_user.id)
        .order_by(Message.sent_at.desc(), Message.id.desc())
        .limit(50)
    ).all()

    unread_count = (
        db.scalar(
            select(func.count(Message.id)).where(
                Message.recipient_id == current_user.id,
                Message.read_at.is_(None),
            )
        )
        or 0
    )

    return {
        "unread_count": unread_count,
        "messages": [
            {
                "id": msg.id,
                "sender_id": msg.sender_id,
                "sender_username": sender_username or "Sistem",
                "subject": msg.subject,
                "body": msg.body,
                "message_type": msg.message_type,
                "sent_at": msg.sent_at.isoformat() if msg.sent_at else None,
                "read_at": msg.read_at.isoformat() if msg.read_at else None,
                "is_read": msg.read_at is not None,
            }
            for msg, sender_username in rows
        ],
    }


@router.post("/read-all")
def mark_all_messages_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    res = db.execute(
        update(Message)
        .where(
            Message.recipient_id == current_user.id,
            Message.read_at.is_(None),
        )
        .values(read_at=utcnow())
    )
    db.commit()
    return {
        "status": "success",
        "marked_count": int(res.rowcount or 0),
    }


@router.post("/{message_id}/read")
def mark_message_read(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    msg = db.scalar(
        select(Message).where(
            Message.id == message_id,
            Message.recipient_id == current_user.id,
        )
    )
    if msg is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mesaj bulunamadı.")

    if msg.read_at is None:
        msg.read_at = utcnow()
        db.commit()
        db.refresh(msg)

    return {
        "status": "success",
        "id": msg.id,
        "read_at": msg.read_at.isoformat() if msg.read_at else None,
    }
