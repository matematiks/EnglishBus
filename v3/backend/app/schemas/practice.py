from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class SentenceCard(BaseModel):
    id: int
    english: str
    turkish: str
    key_word: Optional[str] = None
    image_url: Optional[str] = None
    audio_en_url: str
    audio_tr_url: str
    is_sentence: bool = True


class PracticeResponse(BaseModel):
    status: str
    message: Optional[str] = None
    word_count_used: int = 0
    unlocked_sentence_count: int = 0
    total_sentence_count: int = 0
    sentences: list[SentenceCard] = []
