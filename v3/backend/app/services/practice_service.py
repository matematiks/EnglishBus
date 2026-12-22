from __future__ import annotations

import hashlib
import logging
import os
import random
import re
import tempfile
import time
import urllib.parse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings, version_asset_url
from app.models.entities import (
    Sentence,
    TranslationCache,
    UserCourseProgress,
    UserSentenceProgress,
    UserWordProgress,
    Word,
)
from app.services.srs_engine import fibonacci

logger = logging.getLogger(__name__)

IRREGULAR_INFLECTIONS: dict[str, str] = {
    "an": "a",
    "does": "do",
    "has": "have",
    "goes": "go",
    "studies": "study",
    "tries": "try",
    "washes": "wash",
    "finishes": "finish",
    "boxes": "box",
    "glasses": "glass",
    "potatoes": "potato",
    "tomatoes": "tomato",
    "sandwiches": "sandwich",
    "knives": "knife",
    "men": "man",
    "women": "woman",
    "babies": "baby",
    "cities": "city",
    "mice": "mouse",
    "buses": "bus",
    "classes": "class",
    "cannot": "can",
}

PHRASE_INFLECTIONS: dict[str, str] = {
    "turns on": "turn on",
    "turns off": "turn off",
    "wakes up": "wake up",
}

FUNCTION_WORDS: frozenset[str] = frozenset(
    {
        "i",
        "you",
        "he",
        "she",
        "it",
        "we",
        "they",
        "me",
        "am",
        "is",
        "are",
        "a",
        "the",
        "to",
        "in",
        "on",
        "and",
        "or",
        "but",
        "not",
        "do",
        "don't",
        "can",
        "can't",
        "yes",
        "no",
        "please",
        "this",
        "my",
        "your",
        "his",
        "her",
        "some",
        "very",
        "mine",
        "yours",
        "hers",
        "ours",
        "theirs",
        "what",
        "where",
        "who",
        "why",
        "because",
        "so",
        "with",
        "from",
        "without",
        "ok",
        "all",
        "more",
    }
)


def extract_required_words(english: str, course_words: list[str]) -> list[str]:
    """
    Cumledeki kelimeleri ve cok kelimeli ifadeleri kursun kelime listesiyle eslestirir.
    Cekimleri (eats->eat, goes->go, apples->apple, an->a vb.) otomatik cozer.
    """
    vocab = {w.strip().lower() for w in course_words if w and w.strip()}
    if not vocab:
        return []

    normalized = english.replace("’", "'").strip().lower()
    matched: list[str] = []
    seen: set[str] = set()

    def _add(tok: str) -> None:
        if tok not in seen:
            seen.add(tok)
            matched.append(tok)

    # 1. Cok kelimeli ifadelerin cekimli halleri (turns on -> turn on)
    for inflected, base_phrase in PHRASE_INFLECTIONS.items():
        if base_phrase in vocab:
            pattern = re.compile(rf"(?<![a-z']){re.escape(inflected)}(?![a-z'])")
            if pattern.search(normalized):
                _add(base_phrase)
                normalized = pattern.sub(" ", normalized)

    # 2. Kurs icindeki cok kelimeli ifadeler (uzundan kisaya)
    multi_phrases = sorted([w for w in vocab if " " in w], key=len, reverse=True)
    for phrase in multi_phrases:
        pattern = re.compile(rf"(?<![a-z']){re.escape(phrase)}(?![a-z'])")
        if pattern.search(normalized):
            _add(phrase)
            normalized = pattern.sub(" ", normalized)

    # 3. Kalan tekil kelimeler
    tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", normalized)
    for tok in tokens:
        if tok in vocab:
            _add(tok)
            continue

        mapped = IRREGULAR_INFLECTIONS.get(tok)
        if mapped and mapped in vocab:
            _add(mapped)
            continue

        candidates: list[str] = []
        if tok.endswith("ies") and len(tok) > 4:
            candidates.append(tok[:-3] + "y")
        if tok.endswith("es") and len(tok) > 3:
            candidates.append(tok[:-2])
            candidates.append(tok[:-1])
        if tok.endswith("s") and len(tok) > 2:
            candidates.append(tok[:-1])

        for cand in candidates:
            if cand in vocab:
                _add(cand)
                break

    return matched


def pick_default_key_word(required_tokens: list[str]) -> Optional[str]:
    """Gorsel eslestirme icin cumledeki en anlamli icerik kelimesini secer."""
    if not required_tokens:
        return None
    content = [t for t in required_tokens if t not in FUNCTION_WORDS]
    if content:
        return content[-1]
    return required_tokens[-1]


def default_translate_en_to_tr(text: str) -> str:
    """deep-translator ile Ingilizce'den Turkce'ye ceviri yapar."""
    from deep_translator import GoogleTranslator

    return GoogleTranslator(source="en", target="tr").translate(text)


def translate_with_cache(
    db: Session,
    text: str,
    translator_fn: Optional[Callable[[str], str]] = None,
    source_lang: str = "en",
    target_lang: str = "tr",
) -> str:
    """Ceviriyi once DB onbelleginden okur; yoksa cevirip kaydeder."""
    cached = db.scalar(
        select(TranslationCache).where(
            TranslationCache.source_lang == source_lang,
            TranslationCache.target_lang == target_lang,
            TranslationCache.source_text == text,
        )
    )
    if cached is not None:
        return cached.translated_text

    fn = translator_fn or default_translate_en_to_tr
    try:
        translated = fn(text)
    except Exception as exc:
        logger.warning("Ceviri servisi hatasi (%s): %s", text, exc)
        return "(Çeviri alınamadı)"

    if not translated:
        return "(Çeviri alınamadı)"

    entry = TranslationCache(
        source_lang=source_lang,
        target_lang=target_lang,
        source_text=text,
        translated_text=translated,
    )
    db.add(entry)
    db.commit()
    return translated


MIN_SENTENCE_REPETITION_COUNT = 5
SENTENCE_MAX_REPS = 4
SENTENCE_STEP_UNIT = 8
SENTENCE_MASTERED_OFFSET = 1_000_000


def complete_practice_sentences(
    db: Session,
    user_id: int,
    course_id: int,
    completed_sentence_ids: list[int],
) -> dict:
    """
    Tamamlanan cumleleri sinirli Fibonacci araliklariyla (rep 1->+8, 2->+8, 3->+16, 4+->kalici)
    atomik olarak kaydeder.
    """
    unique_ids = list(dict.fromkeys(sid for sid in completed_sentence_ids if sid > 0))
    if not unique_ids:
        return {
            "status": "success",
            "updated_count": 0,
            "sentence_step": 0,
            "mastered_count": 0,
        }

    valid_ids = [
        sid
        for sid in db.scalars(
            select(Sentence.id).where(
                Sentence.course_id == course_id,
                Sentence.id.in_(unique_ids),
            )
        ).all()
    ]
    if not valid_ids:
        return {
            "status": "success",
            "updated_count": 0,
            "sentence_step": int(
                db.scalar(
                    select(func.coalesce(func.sum(UserSentenceProgress.seen_count), 0)).where(
                        UserSentenceProgress.user_id == user_id,
                        UserSentenceProgress.course_id == course_id,
                    )
                )
                or 0
            ),
            "mastered_count": int(
                db.scalar(
                    select(func.count(UserSentenceProgress.sentence_id)).where(
                        UserSentenceProgress.user_id == user_id,
                        UserSentenceProgress.course_id == course_id,
                        UserSentenceProgress.seen_count >= SENTENCE_MAX_REPS,
                    )
                )
                or 0
            ),
        }

    current_clock = int(
        db.scalar(
            select(func.coalesce(func.sum(UserSentenceProgress.seen_count), 0)).where(
                UserSentenceProgress.user_id == user_id,
                UserSentenceProgress.course_id == course_id,
            )
        )
        or 0
    )
    new_clock = current_clock + len(valid_ids)
    now = datetime.now(timezone.utc)

    try:
        for sid in valid_ids:
            row = db.get(UserSentenceProgress, (user_id, sid))
            if row is None:
                seen_count = 1
                next_step = new_clock + fibonacci(seen_count) * SENTENCE_STEP_UNIT
                db.add(
                    UserSentenceProgress(
                        user_id=user_id,
                        sentence_id=sid,
                        course_id=course_id,
                        seen_count=seen_count,
                        next_review_step=next_step,
                        last_seen_at=now,
                    )
                )
            else:
                seen_count = int(row.seen_count) + 1
                row.seen_count = seen_count
                row.last_seen_at = now
                if seen_count < SENTENCE_MAX_REPS:
                    row.next_review_step = new_clock + fibonacci(seen_count) * SENTENCE_STEP_UNIT
                else:
                    row.next_review_step = new_clock + SENTENCE_MASTERED_OFFSET

        db.flush()
        mastered_count = int(
            db.scalar(
                select(func.count(UserSentenceProgress.sentence_id)).where(
                    UserSentenceProgress.user_id == user_id,
                    UserSentenceProgress.course_id == course_id,
                    UserSentenceProgress.seen_count >= SENTENCE_MAX_REPS,
                )
            )
            or 0
        )
        db.commit()
        return {
            "status": "success",
            "updated_count": len(valid_ids),
            "sentence_step": new_clock,
            "mastered_count": mastered_count,
        }
    except Exception:
        db.rollback()
        raise


def compute_word_fibonacci_weight(rep: int, next_review_step: int, current_step: int) -> float:
    """
    Fibonacci tekrar seviyesine gore cumle secim agirligi hesaplar.
    Cumle havuzu rep >= 5 seviyesinde acilir: rel_rep=rep-4 ile
    rep=5->Fib(1)=1, rep=6->Fib(2)=1, rep=7->Fib(3)=2, rep=8->Fib(4)=3...
    """
    rel_rep = max(1, rep - MIN_SENTENCE_REPETITION_COUNT + 1)
    base = 1.0 / max(1, fibonacci(rel_rep))
    fresh_mult = 1.6 if rep == MIN_SENTENCE_REPETITION_COUNT else 1.0
    due_mult = 1.4 if next_review_step <= current_step else 1.0
    return base * fresh_mult * due_mult


def _pick_sentence_from_bucket(
    bucket: list[Sentence],
    used_ids: set[int],
    used_keywords: set[str],
) -> Optional[Sentence]:
    """Kovadan oturumda henuz secilmemis ve mumkunse farkli key_word tasiyan bir cumle secer."""
    available = [s for s in bucket if s.id not in used_ids]
    if not available:
        return None
    diverse = [
        s for s in available
        if (s.key_word or "").strip().lower() not in used_keywords
    ]
    picked = random.choice(diverse if diverse else available)
    used_ids.add(picked.id)
    kw = (picked.key_word or "").strip().lower()
    if kw:
        used_keywords.add(kw)
    return picked


def _select_sentences_fibonacci(
    unlocked: list[Sentence],
    req_map: dict[int, list[str]],
    word_stats: dict[str, dict],
    limit: int,
) -> list[Sentence]:
    """
    2 asamali Fibonacci agirlikli cumle secicisi:
    - Asama A: Havuza yeni giren en taze (rep <= 6) 1-2 kelimeyi garanti one cikarir.
    - Asama B: Kalan slotlari kelime kovalarindan 1/Fib(rel_rep) agirligi ve key_word cesitliligiyle secer.
    """
    if len(unlocked) <= limit:
        chosen = list(unlocked)
        random.shuffle(chosen)
        return chosen

    buckets: dict[str, list[Sentence]] = defaultdict(list)
    for s in unlocked:
        reqs = [t for t in req_map.get(s.id, []) if t in word_stats]
        if reqs:
            anchor = min(
                reqs,
                key=lambda t: (
                    word_stats[t]["rep"],
                    -word_stats[t]["promoted_ts"],
                    -word_stats[t]["order_num"],
                ),
            )
        else:
            anchor = "__any__"
        buckets[anchor].append(s)

    chosen: list[Sentence] = []
    used_ids: set[int] = set()
    used_keywords: set[str] = set()

    # Asama A: Taze kelime garantisi (rep <= 6)
    fresh_anchors = sorted(
        [
            a
            for a in buckets
            if a in word_stats and word_stats[a]["rep"] <= MIN_SENTENCE_REPETITION_COUNT + 1
        ],
        key=lambda a: (
            word_stats[a]["rep"],
            -word_stats[a]["promoted_ts"],
            -word_stats[a]["order_num"],
        ),
    )
    guarantee_slots = min(2 if limit >= 4 else 1, len(fresh_anchors))
    guaranteed_used: set[str] = set()
    for anchor in fresh_anchors[:guarantee_slots]:
        picked = _pick_sentence_from_bucket(buckets[anchor], used_ids, used_keywords)
        if picked is not None:
            chosen.append(picked)
            guaranteed_used.add(anchor)

    # Asama B: Fibonacci agirlikli cekim (once garanti disi kovalar, gerekirse tum aktif kovalar)
    def _remaining_anchors(exclude: set[str]) -> list[str]:
        return [
            a for a, sents in buckets.items()
            if a not in exclude and any(s.id not in used_ids for s in sents)
        ]

    # Ilk tur: her kovadan en fazla 1 (garanti edilen kovalar haric)
    round_excluded = set(guaranteed_used)
    while len(chosen) < limit:
        candidates = _remaining_anchors(round_excluded)
        if not candidates:
            # Tum farkli kovalar gezildi; kalan bosluk icin tum uygun kovalardan devam et
            round_excluded = set()
            candidates = _remaining_anchors(round_excluded)
            if not candidates:
                break
        weights = [
            word_stats[a]["weight"] if a in word_stats else 0.05
            for a in candidates
        ]
        chosen_anchor = random.choices(candidates, weights=weights, k=1)[0]
        picked = _pick_sentence_from_bucket(buckets[chosen_anchor], used_ids, used_keywords)
        if picked is not None:
            chosen.append(picked)
        round_excluded.add(chosen_anchor)

    random.shuffle(chosen)
    return chosen


def _resolve_valid_image_url(url: Optional[str]) -> Optional[str]:
    """Yerel /assets/ gorselinin diskte gercekten var olup olmadigini dogrular."""
    if not url:
        return None
    clean = url.strip()
    if not clean:
        return None
    if clean.startswith("/assets/"):
        path_only = clean.split("?", 1)[0]
        rel = path_only[len("/assets/"):]
        if not (settings.LEGACY_ASSETS_DIR / rel).is_file():
            return None
        return version_asset_url(clean)
    return clean


def generate_practice_sentences(
    db: Session,
    user_id: int,
    course_id: int,
    limit: int = 8,
    exclude_ids: Optional[set[int]] = None,
) -> dict:
    """
    Saf B cumle pratigi: Kullanicinin kursta en az 5 tekrara (repetition_count >= 5)
    ulasmiş kelimelerinin tamamiyla acilan statik veritabani cumlelerini Fibonacci agirlikli secer.
    """
    course_progress = db.get(UserCourseProgress, (user_id, course_id))
    current_step = int(course_progress.current_step) if course_progress else 1

    known_progress_rows = db.execute(
        select(
            Word.english,
            Word.order_number,
            UserWordProgress.repetition_count,
            UserWordProgress.next_review_step,
            UserWordProgress.first_learned_at,
            UserWordProgress.last_updated,
        )
        .join(UserWordProgress, UserWordProgress.word_id == Word.id)
        .where(
            UserWordProgress.user_id == user_id,
            Word.course_id == course_id,
            UserWordProgress.repetition_count >= MIN_SENTENCE_REPETITION_COUNT,
        )
    ).all()

    word_stats: dict[str, dict] = {}
    for eng, order_num, rep_cnt, next_step, first_dt, last_dt in known_progress_rows:
        tok = (eng or "").strip().lower()
        if not tok:
            continue
        rep_i = int(rep_cnt)
        next_i = int(next_step)
        ref_dt = last_dt or first_dt
        promoted_ts = ref_dt.timestamp() if ref_dt is not None else 0.0
        w = compute_word_fibonacci_weight(rep_i, next_i, current_step)
        prev = word_stats.get(tok)
        if prev is None or rep_i < prev["rep"]:
            word_stats[tok] = {
                "rep": rep_i,
                "next_step": next_i,
                "promoted_ts": promoted_ts,
                "order_num": int(order_num),
                "weight": w,
            }

    known_set = set(word_stats.keys())

    all_sentences = list(
        db.scalars(
            select(Sentence)
            .where(Sentence.course_id == course_id)
            .order_by(Sentence.order_number.asc(), Sentence.id.asc())
        )
    )
    total_sentence_count = len(all_sentences)

    if not known_set or total_sentence_count == 0:
        return {
            "status": "insufficient_vocabulary",
            "message": (
                "Cümle pratiği için bu kursta henüz hazır cümle yok."
                if total_sentence_count == 0
                else "Cümle pratiği için kelimelerin en az 5 tekrara ulaşması gerekir. Birkaç adım daha kelime çalışın."
            ),
            "word_count_used": len(known_set),
            "unlocked_sentence_count": 0,
            "total_sentence_count": total_sentence_count,
            "sentences": [],
        }

    unlocked: list[Sentence] = []
    req_map: dict[int, list[str]] = {}
    for s in all_sentences:
        req = [tok.strip().lower() for tok in (s.required_words or "").split(",") if tok.strip()]
        if req:
            if all(tok in known_set for tok in req):
                unlocked.append(s)
                req_map[s.id] = req
        else:
            unlocked.append(s)
            req_map[s.id] = []

    unlocked_count = len(unlocked)
    if unlocked_count == 0:
        return {
            "status": "insufficient_vocabulary",
            "message": "Öğrendiğiniz kelimelerle açılan cümle henüz yok. Birkaç kelime daha çalışın.",
            "word_count_used": len(known_set),
            "unlocked_sentence_count": 0,
            "total_sentence_count": total_sentence_count,
            "sentences": [],
        }

    progress_rows = list(
        db.scalars(
            select(UserSentenceProgress).where(
                UserSentenceProgress.user_id == user_id,
                UserSentenceProgress.course_id == course_id,
            )
        )
    )
    progress_map: dict[int, UserSentenceProgress] = {r.sentence_id: r for r in progress_rows}
    sentence_step = sum(int(r.seen_count) for r in progress_rows)

    seen_sentence_count = 0
    mastered_sentence_count = 0
    due_sentence_count = 0
    for s in unlocked:
        pr = progress_map.get(s.id)
        if pr is not None and pr.seen_count > 0:
            seen_sentence_count += 1
            if pr.seen_count >= SENTENCE_MAX_REPS:
                mastered_sentence_count += 1
            elif pr.next_review_step <= sentence_step:
                due_sentence_count += 1

    excluded = exclude_ids or set()
    pool = [s for s in unlocked if s.id not in excluded] if excluded else list(unlocked)
    if not pool:
        pool = list(unlocked)

    due_reviews: list[Sentence] = []
    unseen: list[Sentence] = []
    upcoming: list[Sentence] = []
    mastered: list[Sentence] = []

    for s in pool:
        pr = progress_map.get(s.id)
        seen_cnt = int(pr.seen_count) if pr is not None else 0
        if seen_cnt == 0:
            unseen.append(s)
        elif seen_cnt >= SENTENCE_MAX_REPS:
            mastered.append(s)
        elif pr is not None and pr.next_review_step <= sentence_step:
            due_reviews.append(s)
        else:
            upcoming.append(s)

    upcoming.sort(
        key=lambda s: (
            progress_map[s.id].next_review_step,
            progress_map[s.id].last_seen_at.timestamp() if progress_map[s.id].last_seen_at else 0.0,
        )
    )
    mastered.sort(
        key=lambda s: progress_map[s.id].last_seen_at.timestamp()
        if progress_map[s.id].last_seen_at
        else 0.0
    )

    chosen: list[Sentence] = []
    chosen_ids: set[int] = set()

    review_cap = min(len(due_reviews), min(3, max(1, (limit + 1) // 3)))
    if review_cap > 0:
        for s in _select_sentences_fibonacci(due_reviews, req_map, word_stats, review_cap):
            if s.id not in chosen_ids:
                chosen.append(s)
                chosen_ids.add(s.id)

    remaining = limit - len(chosen)
    if remaining > 0 and unseen:
        for s in _select_sentences_fibonacci(unseen, req_map, word_stats, remaining):
            if s.id not in chosen_ids:
                chosen.append(s)
                chosen_ids.add(s.id)

    if len(chosen) < limit:
        for s in upcoming:
            if len(chosen) >= limit:
                break
            if s.id not in chosen_ids:
                chosen.append(s)
                chosen_ids.add(s.id)

    if len(chosen) < limit:
        for s in mastered:
            if len(chosen) >= limit:
                break
            if s.id not in chosen_ids:
                chosen.append(s)
                chosen_ids.add(s.id)

    random.shuffle(chosen)

    # Kurstaki kelime gorsellerini tek sorguda haritala (diskte olmayan yerel /assets/ gorsellerini ele)
    word_images = dict(
        db.execute(
            select(Word.english, Word.image_url).where(
                Word.course_id == course_id,
                Word.image_url.is_not(None),
            )
        ).all()
    )
    image_map: dict[str, str] = {}
    for eng, url in word_images.items():
        if not eng:
            continue
        valid_url = _resolve_valid_image_url(url)
        if valid_url:
            image_map[eng.strip().lower()] = valid_url

    formatted: list[dict] = []
    for s in chosen:
        image_url = _resolve_valid_image_url(s.image_url)
        if not image_url and s.key_word:
            image_url = image_map.get(s.key_word.strip().lower())
        if not image_url:
            for tok in (s.required_words or "").split(","):
                clean_tok = tok.strip().lower()
                if clean_tok and clean_tok not in FUNCTION_WORDS and clean_tok in image_map:
                    image_url = image_map[clean_tok]
                    break

        audio_en = version_asset_url(
            s.audio_en_url or f"/api/audio/tts?lang=en&text={urllib.parse.quote(s.english)}"
        )
        audio_tr = version_asset_url(
            s.audio_tr_url or f"/api/audio/tts?lang=tr&text={urllib.parse.quote(s.turkish)}"
        )

        pr = progress_map.get(s.id)
        seen_cnt = int(pr.seen_count) if pr is not None else 0
        if seen_cnt == 0:
            card_type = "NEW"
        elif seen_cnt >= SENTENCE_MAX_REPS:
            card_type = "MASTERED"
        else:
            card_type = "REVIEW"

        formatted.append(
            {
                "id": s.id,
                "english": s.english,
                "turkish": s.turkish,
                "key_word": s.key_word,
                "image_url": image_url,
                "audio_en_url": audio_en,
                "audio_tr_url": audio_tr,
                "is_sentence": True,
                "seen_count": seen_cnt,
                "card_type": card_type,
            }
        )

    return {
        "status": "success",
        "word_count_used": len(known_set),
        "unlocked_sentence_count": unlocked_count,
        "total_sentence_count": total_sentence_count,
        "seen_sentence_count": seen_sentence_count,
        "mastered_sentence_count": mastered_sentence_count,
        "due_sentence_count": due_sentence_count,
        "sentences": formatted,
    }


_TTS_PROVIDER_COOLDOWN_SECONDS = 300.0
_provider_blocked_until: dict[str, float] = {"elevenlabs": 0.0, "edge": 0.0}


def _synthesize_edge_tts_bytes(text: str, voice: str, rate: str) -> bytes:
    import asyncio
    import concurrent.futures
    import edge_tts

    async def _run() -> bytes:
        chunks: list[bytes] = []
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        async for chunk in comm.stream():
            if chunk.get("type") == "audio":
                chunks.append(chunk["data"])
        return b"".join(chunks)

    async def _run_bounded() -> bytes:
        return await asyncio.wait_for(_run(), timeout=6.0)

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_run_bounded())

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(_run_bounded())).result()


def _synthesize_elevenlabs_bytes(text: str, lang: str) -> bytes:
    """ElevenLabs REST API ile MP3 ses byte'lari uretir."""
    import json
    import urllib.request

    api_key = settings.ELEVENLABS_API_KEY
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY tanimli degil.")

    voice_id = (
        settings.ELEVENLABS_VOICE_ID_TR if lang == "tr" else settings.ELEVENLABS_VOICE_ID_EN
    )
    model_id = settings.ELEVENLABS_MODEL_ID
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
    payload = {
        "text": text,
        "model_id": model_id,
        "language_code": "tr" if lang == "tr" else "en",
        "voice_settings": {
            "stability": 0.60,
            "similarity_boost": 0.75,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        return resp.read()


def _write_cache_atomic(target_dir: Path, cache_file: Path, audio_bytes: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".tts_", suffix=".tmp", dir=str(target_dir))
    try:
        with os.fdopen(fd, "wb") as tmp_fp:
            tmp_fp.write(audio_bytes)
        os.replace(tmp_name, cache_file)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def get_or_create_tts_audio(
    text: str,
    lang: str,
    cache_dir: Optional[Path] = None,
) -> bytes:
    """
    TTS ses dosyasini oncelikle ElevenLabs (tanimliysa), ardindan Azure Neural (edge-tts)
    ve son olarak gTTS yedegi ile uretir; diskte SHA-256 anahtariyla onbellekler ve MP3 dondurur.
    """
    target_dir = cache_dir or settings.TTS_CACHE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    if settings.ELEVENLABS_API_KEY:
        el_voice_id = (
            settings.ELEVENLABS_VOICE_ID_TR
            if lang == "tr"
            else settings.ELEVENLABS_VOICE_ID_EN
        )
        el_model = settings.ELEVENLABS_MODEL_ID
        el_digest = hashlib.sha256(
            f"el_v1:{el_model}:{el_voice_id}:{lang}:{text}".encode("utf-8")
        ).hexdigest()[:24]
        el_cache_file = target_dir / f"{lang}_el_{el_digest}.mp3"

        if el_cache_file.exists() and el_cache_file.stat().st_size > 800:
            return el_cache_file.read_bytes()

        if time.monotonic() >= _provider_blocked_until["elevenlabs"]:
            try:
                el_bytes = _synthesize_elevenlabs_bytes(text, lang)
                if len(el_bytes) > 800:
                    _write_cache_atomic(target_dir, el_cache_file, el_bytes)
                    return el_bytes
            except Exception as exc:
                _provider_blocked_until["elevenlabs"] = (
                    time.monotonic() + _TTS_PROVIDER_COOLDOWN_SECONDS
                )
                logger.warning(
                    "ElevenLabs TTS basarisiz (%ss cooldown), fallback kullaniliyor: %s",
                    int(_TTS_PROVIDER_COOLDOWN_SECONDS),
                    exc,
                )

    voice = "tr-TR-EmelNeural" if lang == "tr" else "en-US-JennyNeural"
    rate = "-5%" if lang == "tr" else "+0%"

    digest = hashlib.sha256(f"edge_v2:{voice}:{rate}:{lang}:{text}".encode("utf-8")).hexdigest()[:24]
    cache_file = target_dir / f"{lang}_edge_{digest}.mp3"

    if cache_file.exists() and cache_file.stat().st_size > 800:
        return cache_file.read_bytes()

    audio_bytes = b""
    if time.monotonic() >= _provider_blocked_until["edge"]:
        try:
            audio_bytes = _synthesize_edge_tts_bytes(text, voice=voice, rate=rate)
        except Exception as exc:
            _provider_blocked_until["edge"] = (
                time.monotonic() + _TTS_PROVIDER_COOLDOWN_SECONDS
            )
            logger.warning(
                "edge-tts basarisiz (%ss cooldown), gTTS yedegine geciliyor: %s",
                int(_TTS_PROVIDER_COOLDOWN_SECONDS),
                exc,
            )
            audio_bytes = b""

    if len(audio_bytes) <= 800:
        from gtts import gTTS
        import io

        tld = "com.tr" if lang == "tr" else "com"
        tts = gTTS(text=text, lang=lang, tld=tld)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        audio_bytes = buf.getvalue()

    _write_cache_atomic(target_dir, cache_file, audio_bytes)
    return audio_bytes
