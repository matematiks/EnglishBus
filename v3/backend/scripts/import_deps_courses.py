from __future__ import annotations

import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from sqlalchemy import select

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal, engine, init_db  # noqa: E402
from app.models.entities import Course, Unit, Word  # noqa: E402


@dataclass(frozen=True)
class CourseSpec:
    csv_rel_path: str
    name: str
    slug: str
    level: str
    order_number: int
    description: str


DEPS_COURSES: list[CourseSpec] = [
    CourseSpec(
        csv_rel_path="kurslar/Pre_A1/deps_pre_a1.csv",
        name="DEPS Pre-A1",
        slug="deps-pre-a1",
        level="Pre-A1",
        order_number=1,
        description="Doğal Edinim ve Pragmatik Sıralama (DEPS) başlangıç çekirdeği — 300 kelime, 6 ünite",
    ),
    CourseSpec(
        csv_rel_path="kurslar/A1/deps_a1.csv",
        name="DEPS A1",
        slug="deps-a1",
        level="A1",
        order_number=2,
        description="Günlük konuşma omurgası, zaman yapıları ve temel iletişim — 450 kelime, 9 ünite",
    ),
    CourseSpec(
        csv_rel_path="kurslar/A2/deps_a2.csv",
        name="DEPS A2",
        slug="deps-a2",
        level="A2",
        order_number=3,
        description="Bağımsız iletişim, soyut kavramlar ve akıcılık köprüsü — 857 kelime, 18 ünite",
    ),
]

SPECIAL_TR_TTS: dict[str, str] = {
    "i am": "ben im",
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


def clean_tr_for_tts(english: str, turkish: str) -> str:
    """Türkçe anlam metnini dinamik gTTS seslendirmesi için temizler."""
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


def _tr_meanings_match(a1_tr: str, deps_tr: str) -> bool:
    """A1 Foundation Türkçe anlamı ile DEPS Türkçe anlamının uyuşup uyuşmadığını kontrol eder."""
    a1_norm = re.sub(r"\s+", " ", a1_tr.strip().lower())
    deps_norm = re.sub(r"\s+", " ", deps_tr.strip().lower())
    if not a1_norm or not deps_norm:
        return False
    if a1_norm == deps_norm:
        return True

    a1_base = _base_tr_meaning(a1_norm)
    deps_base = _base_tr_meaning(deps_norm)
    if a1_base and deps_base:
        if a1_base in deps_norm or deps_base in a1_norm:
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


def load_media_lookup() -> dict[str, dict[str, str]]:
    """kurslar/Pre_A1/media/media_manifest.json dosyasından diskte doğrulanmış medya tablosu yükler."""
    media_dir = REPO_ROOT / "kurslar" / "Pre_A1" / "media"
    manifest_path = media_dir / "media_manifest.json"
    if not manifest_path.exists():
        return {}
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        k.strip().lower(): {
            "turkish": (v.get("turkish") or "").strip(),
            "image_file": (v.get("image_file") or "").strip(),
            "audio_en_file": (v.get("audio_en_file") or "").strip(),
            "audio_tr_file": (v.get("audio_tr_file") or "").strip(),
        }
        for k, v in raw.items()
    }


def resolve_media(
    english: str,
    turkish: str,
    media_lookup: dict[str, dict[str, str]],
) -> tuple[Optional[str], str, str, dict[str, int]]:
    """Kelime için diskte mevcut görsel/MP3 varsa bağlar, yoksa güvenli fallback/TTS URL döndürür."""
    media_dir = REPO_ROOT / "kurslar" / "Pre_A1" / "media"
    entry = media_lookup.get(english.strip().lower())

    image_url: Optional[str] = None
    audio_en_url: Optional[str] = None
    audio_tr_url: Optional[str] = None
    flags = {"local_img": 0, "local_en": 0, "local_tr": 0, "tts_en": 0, "tts_tr": 0}

    if entry:
        img_file = entry["image_file"]
        if img_file and (media_dir / "images" / img_file).is_file():
            image_url = f"/assets/Pre_A1/media/images/{img_file}"
            flags["local_img"] = 1

        en_file = entry["audio_en_file"]
        if en_file and (media_dir / "ing_audio" / en_file).is_file():
            audio_en_url = f"/assets/Pre_A1/media/ing_audio/{en_file}"
            flags["local_en"] = 1

        tr_file = entry["audio_tr_file"]
        if (
            tr_file
            and (media_dir / "tr_audio" / tr_file).is_file()
            and (not entry["turkish"] or _tr_meanings_match(entry["turkish"], turkish))
        ):
            audio_tr_url = f"/assets/Pre_A1/media/tr_audio/{tr_file}"
            flags["local_tr"] = 1

    if image_url is None:
        slug_webp = re.sub(r"[^a-z0-9]+", "_", english.strip().lower()).strip("_") + ".webp"
        if (media_dir / "images" / slug_webp).is_file():
            image_url = f"/assets/Pre_A1/media/images/{slug_webp}"
            flags["local_img"] = 1

    if audio_en_url is None:
        audio_en_url = _build_tts_url(english, "en")
        flags["tts_en"] = 1

    if audio_tr_url is None:
        tr_tts_text = clean_tr_for_tts(english, turkish)
        audio_tr_url = _build_tts_url(tr_tts_text, "tr")
        flags["tts_tr"] = 1

    return image_url, audio_en_url, audio_tr_url, flags


def import_deps_courses() -> None:
    init_db(engine)
    media_lookup = load_media_lookup()

    with SessionLocal() as db:
        for spec in DEPS_COURSES:
            csv_path = REPO_ROOT / spec.csv_rel_path
            if not csv_path.exists():
                raise FileNotFoundError(f"DEPS CSV bulunamadi: {csv_path}")

            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))

            if not rows:
                raise ValueError(f"DEPS CSV bos: {csv_path}")

            course = db.scalar(select(Course).where(Course.slug == spec.slug))
            course_created = False
            if course is None:
                course = Course(
                    name=spec.name,
                    slug=spec.slug,
                    level=spec.level,
                    description=spec.description,
                    order_number=spec.order_number,
                    lock_units=True,
                    is_published=True,
                )
                db.add(course)
                db.flush()
                course_created = True
            else:
                course.name = spec.name
                course.level = spec.level
                course.description = spec.description
                course.order_number = spec.order_number
                course.lock_units = True
                course.is_published = True

            unit_numbers = sorted({int(r["unit_no"]) for r in rows})
            unit_map: dict[int, Unit] = {}
            units_added = 0
            for unit_no in unit_numbers:
                unit = db.scalar(
                    select(Unit).where(
                        Unit.course_id == course.id,
                        Unit.order_number == unit_no,
                    )
                )
                if unit is None:
                    unit = Unit(
                        course_id=course.id,
                        name=f"Unit {unit_no}",
                        stop_label=f"Stop {unit_no:02d}",
                        order_number=unit_no,
                    )
                    db.add(unit)
                    db.flush()
                    units_added += 1
                else:
                    unit.name = f"Unit {unit_no}"
                    unit.stop_label = f"Stop {unit_no:02d}"
                unit_map[unit_no] = unit

            words_added = 0
            words_updated = 0
            stats = {"local_img": 0, "local_en": 0, "local_tr": 0, "tts_en": 0, "tts_tr": 0}

            for row in rows:
                order_num = int(row["id"])
                unit_no = int(row["unit_no"])
                english = row["word"].strip()
                turkish = row["turkish"].strip()
                unit = unit_map[unit_no]

                image_url, audio_en_url, audio_tr_url, flags = resolve_media(
                    english=english,
                    turkish=turkish,
                    media_lookup=media_lookup,
                )
                for k, v in flags.items():
                    stats[k] += v

                existing_word = db.scalar(
                    select(Word).where(
                        Word.course_id == course.id,
                        Word.order_number == order_num,
                    )
                )
                if existing_word is None:
                    db.add(
                        Word(
                            course_id=course.id,
                            unit_id=unit.id,
                            english=english,
                            turkish=turkish,
                            image_url=image_url,
                            audio_en_url=audio_en_url,
                            audio_tr_url=audio_tr_url,
                            order_number=order_num,
                        )
                    )
                    words_added += 1
                else:
                    existing_word.unit_id = unit.id
                    existing_word.english = english
                    existing_word.turkish = turkish
                    existing_word.image_url = image_url
                    existing_word.audio_en_url = audio_en_url
                    existing_word.audio_tr_url = audio_tr_url
                    words_updated += 1

            db.commit()
            print(
                f"[{spec.name}] kurs_yeni={int(course_created)}, unite_yeni={units_added}, "
                f"kelime_yeni={words_added}, kelime_guncel={words_updated} | "
                f"gorsel={stats['local_img']}, en_mp3={stats['local_en']}, en_tts={stats['tts_en']}, "
                f"tr_mp3={stats['local_tr']}, tr_tts={stats['tts_tr']}"
            )


if __name__ == "__main__":
    import_deps_courses()
