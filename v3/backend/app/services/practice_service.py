from __future__ import annotations

import hashlib
import logging
import os
import random
import re
import tempfile
import urllib.parse
from collections import defaultdict
from pathlib import Path
from typing import Callable, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import (
    Sentence,
    TranslationCache,
    UserCourseProgress,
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

    excluded = exclude_ids or set()
    pool = [s for s in unlocked if s.id not in excluded] if excluded else unlocked
    if not pool:
        pool = unlocked

    chosen = _select_sentences_fibonacci(pool, req_map, word_stats, limit)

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

        audio_en = s.audio_en_url or f"/api/audio/tts?lang=en&v=2&text={urllib.parse.quote(s.english)}"
        audio_tr = s.audio_tr_url or f"/api/audio/tts?lang=tr&v=2&text={urllib.parse.quote(s.turkish)}"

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
            }
        )

    return {
        "status": "success",
        "word_count_used": len(known_set),
        "unlocked_sentence_count": unlocked_count,
        "total_sentence_count": total_sentence_count,
        "sentences": formatted,
    }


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

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_run())

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(_run())).result()


def get_or_create_tts_audio(
    text: str,
    lang: str,
    cache_dir: Optional[Path] = None,
) -> bytes:
    """
    TTS ses dosyasini Azure Neural (edge-tts) ile uretir (hata durumunda gTTS yedegine duser),
    diskte SHA-256 anahtariyla onbellekler ve MP3 byte'lari dondurur.
    """
    target_dir = cache_dir or settings.TTS_CACHE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    voice = "tr-TR-EmelNeural" if lang == "tr" else "en-GB-SoniaNeural"
    rate = "-5%" if lang == "tr" else "+0%"

    digest = hashlib.sha256(f"edge_v2:{voice}:{rate}:{lang}:{text}".encode("utf-8")).hexdigest()[:24]
    cache_file = target_dir / f"{lang}_edge_{digest}.mp3"

    if cache_file.exists() and cache_file.stat().st_size > 800:
        return cache_file.read_bytes()

    audio_bytes = b""
    try:
        audio_bytes = _synthesize_edge_tts_bytes(text, voice=voice, rate=rate)
    except Exception:
        audio_bytes = b""

    if len(audio_bytes) <= 800:
        from gtts import gTTS
        import io

        tld = "com.tr" if lang == "tr" else "com"
        tts = gTTS(text=text, lang=lang, tld=tld)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        audio_bytes = buf.getvalue()

    fd, tmp_name = tempfile.mkstemp(prefix=".tts_", suffix=".tmp", dir=str(target_dir))
    try:
        with os.fdopen(fd, "wb") as tmp_fp:
            tmp_fp.write(audio_bytes)
        os.replace(tmp_name, cache_file)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return audio_bytes
