from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class SentenceCard(BaseModel):
    id: int
    english: str
    turkish: str
    key_word: Optional[str] = None
    image_url: Optional[str] = None
    audio_en_url: str
    audio_tr_url: str
    is_sentence: bool = True
    seen_count: int = 0
    card_type: str = "NEW"


class PracticeSentencesRequest(BaseModel):
    course_id: int = Field(..., ge=1)
    limit: int = Field(default=8, ge=1, le=50)
    exclude_ids: list[int] = Field(default_factory=list, max_length=10000)


class PracticeCompleteRequest(BaseModel):
    course_id: int = Field(..., ge=1)
    completed_sentence_ids: list[int] = Field(..., min_length=1, max_length=200)


class PracticeCompleteResponse(BaseModel):
    status: str
    updated_count: int = 0
    sentence_step: int = 0
    mastered_count: int = 0


class PracticeResponse(BaseModel):
    status: str
    message: Optional[str] = None
    word_count_used: int = 0
    unlocked_sentence_count: int = 0
    total_sentence_count: int = 0
    seen_sentence_count: int = 0
    mastered_sentence_count: int = 0
    due_sentence_count: int = 0
    sentences: list[SentenceCard] = []
