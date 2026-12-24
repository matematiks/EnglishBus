from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional
from urllib.parse import quote

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent.parent
MEDIA_DIR = REPO_ROOT / "kurslar" / "media"
MEDIA_MANIFEST_PATH = MEDIA_DIR / "media_manifest.json"

SPECIAL_TR_TTS: dict[str, str] = {
    "i am": "ben",
    "you are": "sen sin",
    "he is": "o dur",
    "she is": "o dur",
    "it is": "o dur",
    "we are": "biz iz",
    "they are": "onlar dır",
    "will": "ecek, acak",
    "would": "erdi, isterdi",
    "was": "idi",
    "were": "idiler",
    "to": "e, a",
    "the": "bilinen tanımlık",
}


def word_slug(text: str) -> str:
    """Kelime veya media_key metnini merkezi dosya adı slug'ına çevirir."""
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def clean_tr_for_tts(english: str, turkish: str) -> str:
    """Türkçe anlam metnini dinamik/ElevenLabs TTS seslendirmesi için temizler."""
    eng_key = english.strip().lower()
    if eng_key in SPECIAL_TR_TTS:
        return SPECIAL_TR_TTS[eng_key]

    s = re.sub(r"\([^)]*\)", "", turkish)
    s = s.replace("...", " ")
    s = s.replace("/", ", ")
    s = re.sub(r"(?:^|\s)-+", " ", s)
    s = re.sub(r"\s*,\s*", ", ", s)
    s = re.sub(r"\s+", " ", s).strip(" ,")
    return s if s else turkish.strip()


def _base_tr_meaning(text: str) -> str:
    """Karşılaştırma için ilk ana Türkçe anlamı normalize eder."""
    no_parens = re.sub(r"\([^)]*\)", "", text.lower())
    first_part = no_parens.split("/")[0].split(",")[0]
    return re.sub(r"\s+", " ", first_part).strip()


def _tr_meanings_match(manifest_tr: str, target_tr: str) -> bool:
    """Merkezi havuzdaki Türkçe ses kaydının hedef Türkçe anlamla uyuşup uyuşmadığını kontrol eder."""
    m_norm = re.sub(r"\s+", " ", manifest_tr.strip().lower())
    t_norm = re.sub(r"\s+", " ", target_tr.strip().lower())
    if not m_norm or not t_norm:
        return False
    if m_norm == t_norm:
        return True

    m_base = _base_tr_meaning(m_norm)
    t_base = _base_tr_meaning(t_norm)
    if m_base and t_base:
        if m_base in t_norm or t_base in m_norm:
            return True
    return False


def _build_tts_url(text: str, lang: str, max_len: int = 280) -> str:
    """Dinamik TTS URL'si oluşturur ve URL uzunluğunu Word sütun sınırına göre güvenceye alır."""
    cleaned = text.strip()
    url = f"/api/audio/tts?text={quote(cleaned, safe='')}&lang={lang}"
    if len(url) <= max_len:
        return url

    shortened = cleaned
    while len(shortened) > 1 and len(f"/api/audio/tts?text={quote(shortened, safe='')}&lang={lang}") > max_len:
        shortened = shortened[:-1].rstrip()
    return f"/api/audio/tts?text={quote(shortened, safe='')}&lang={lang}"


def load_media_manifest() -> dict[str, dict[str, str]]:
    """kurslar/media/media_manifest.json dosyasından slug/kelime anahtarlı medya tablosu yükler."""
    if not MEDIA_MANIFEST_PATH.is_file():
        return {}
    raw = json.loads(MEDIA_MANIFEST_PATH.read_text(encoding="utf-8"))
    lookup: dict[str, dict[str, str]] = {}
    for k, v in raw.items():
        slug = (v.get("slug") or word_slug(k)).strip().lower()
        entry = {
            "slug": slug,
            "turkish": (v.get("turkish") or "").strip(),
            "image_file": (v.get("image_file") or f"{slug}.webp").strip(),
            "audio_en_file": (v.get("audio_en_file") or f"{slug}.mp3").strip(),
            "audio_tr_file": (v.get("audio_tr_file") or f"{slug}.mp3").strip(),
        }
        lookup[k.strip().lower()] = entry
        if slug:
            lookup.setdefault(slug, entry)
    return lookup


def resolve_word_media(
    english: str,
    turkish: str,
    media_key: Optional[str] = None,
    media_lookup: Optional[dict[str, dict[str, str]]] = None,
) -> tuple[Optional[str], str, str, dict[str, int]]:
    """Merkezi kurslar/media/ havuzundan diskte doğrulanmış görsel/ses URL'lerini çözer."""
    explicit_key = bool(media_key and media_key.strip())
    slug = word_slug(media_key) if explicit_key else word_slug(english)

    lookup = media_lookup if media_lookup is not None else {}
    entry = lookup.get(slug) or lookup.get(english.strip().lower())

    image_url: Optional[str] = None
    audio_en_url: Optional[str] = None
    audio_tr_url: Optional[str] = None
    flags = {"local_img": 0, "local_en": 0, "local_tr": 0, "tts_en": 0, "tts_tr": 0}

    if slug:
        if (MEDIA_DIR / "images" / f"{slug}.webp").is_file():
            image_url = f"/assets/media/images/{slug}.webp"
            flags["local_img"] = 1

        if (MEDIA_DIR / "audio_en" / f"{slug}.mp3").is_file():
            audio_en_url = f"/assets/media/audio_en/{slug}.mp3"
            flags["local_en"] = 1

        if (MEDIA_DIR / "audio_tr" / f"{slug}.mp3").is_file():
            tr_ok = (
                explicit_key
                or entry is None
                or not entry.get("turkish")
                or _tr_meanings_match(entry["turkish"], turkish)
            )
            if tr_ok:
                audio_tr_url = f"/assets/media/audio_tr/{slug}.mp3"
                flags["local_tr"] = 1

    if audio_en_url is None:
        audio_en_url = _build_tts_url(english, "en")
        flags["tts_en"] = 1

    if audio_tr_url is None:
        tr_tts_text = clean_tr_for_tts(english, turkish)
        audio_tr_url = _build_tts_url(tr_tts_text, "tr")
        flags["tts_tr"] = 1

    return image_url, audio_en_url, audio_tr_url, flags
