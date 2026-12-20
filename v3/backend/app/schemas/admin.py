from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class SystemSettingsUpdateRequest(BaseModel):
    require_student_approval: Optional[bool] = None
    maintenance_mode: Optional[bool] = None
    maintenance_message: Optional[str] = Field(default=None, max_length=500)


class UserRoleUpdateRequest(BaseModel):
    role: Literal["student", "teacher", "admin"]


class UserPasswordResetRequest(BaseModel):
    new_password: str = Field(min_length=6, max_length=128)


class CourseCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: Optional[str] = Field(default=None, max_length=120)
    level: str = Field(default="A1", max_length=32)
    description: str = Field(default="", max_length=500)
    order_number: Optional[int] = Field(default=None, ge=1)
    lock_units: bool = True
    is_published: bool = True


class CourseUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=120)
    level: Optional[str] = Field(default=None, max_length=32)
    description: Optional[str] = Field(default=None, max_length=500)
    order_number: Optional[int] = Field(default=None, ge=1)
    lock_units: Optional[bool] = None
    is_published: Optional[bool] = None


class UnitCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    stop_label: Optional[str] = Field(default=None, max_length=120)
    order_number: Optional[int] = Field(default=None, ge=1)


class UnitUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    stop_label: Optional[str] = Field(default=None, max_length=120)
    order_number: Optional[int] = Field(default=None, ge=1)


class WordCreateRequest(BaseModel):
    english: str = Field(min_length=1, max_length=150)
    turkish: str = Field(min_length=1, max_length=150)
    image_url: Optional[str] = Field(default=None, max_length=255)
    audio_en_url: Optional[str] = Field(default=None, max_length=255)
    audio_tr_url: Optional[str] = Field(default=None, max_length=255)
    order_number: Optional[int] = Field(default=None, ge=1)


class WordBulkCreateRequest(BaseModel):
    lines_text: str = Field(min_length=1)


class WordUpdateRequest(BaseModel):
    english: Optional[str] = Field(default=None, min_length=1, max_length=150)
    turkish: Optional[str] = Field(default=None, min_length=1, max_length=150)
    image_url: Optional[str] = Field(default=None, max_length=255)
    audio_en_url: Optional[str] = Field(default=None, max_length=255)
    audio_tr_url: Optional[str] = Field(default=None, max_length=255)
    order_number: Optional[int] = Field(default=None, ge=1)


class AdminMessageSendRequest(BaseModel):
    recipient_id: Optional[int] = None
    role_filter: Optional[Literal["all", "student", "teacher", "admin"]] = "all"
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)
    message_type: str = Field(default="announcement", max_length=32)


class TeacherMessageSendRequest(BaseModel):
    recipient_id: Optional[int] = None
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)


class TeacherNoteCreateRequest(BaseModel):
    student_id: int
    note: str = Field(min_length=1, max_length=2000)


class StudentGoalCreateRequest(BaseModel):
    student_id: int
    title: str = Field(min_length=1, max_length=200)
    target_words: int = Field(default=20, ge=1, le=5000)
    deadline: Optional[str] = Field(default=None, max_length=32)


class BackupRestoreUploadRequest(BaseModel):
    backup_data: dict
    mode: Literal["merge"] = "merge"


class SentenceCreateRequest(BaseModel):
    english: str = Field(min_length=1, max_length=400)
    turkish: str = Field(min_length=1, max_length=400)
    unit_id: Optional[int] = None
    key_word: Optional[str] = Field(default=None, max_length=120)
    required_words: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=300)
    audio_en_url: Optional[str] = Field(default=None, max_length=300)
    audio_tr_url: Optional[str] = Field(default=None, max_length=300)
    order_number: Optional[int] = Field(default=None, ge=1)


class SentenceBulkCreateRequest(BaseModel):
    lines_text: str = Field(min_length=1)
    unit_id: Optional[int] = None


class SentenceUpdateRequest(BaseModel):
    english: Optional[str] = Field(default=None, min_length=1, max_length=400)
    turkish: Optional[str] = Field(default=None, min_length=1, max_length=400)
    unit_id: Optional[int] = None
    key_word: Optional[str] = Field(default=None, max_length=120)
    required_words: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=300)
    audio_en_url: Optional[str] = Field(default=None, max_length=300)
    audio_tr_url: Optional[str] = Field(default=None, max_length=300)
    order_number: Optional[int] = Field(default=None, ge=1)
