from __future__ import annotations

import csv
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from sqlalchemy import select

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
REPO_ROOT = BACKEND_DIR.parent.parent
for p in (str(SCRIPT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.database import SessionLocal, engine, init_db  # noqa: E402
from app.models.entities import Course, Unit, Word  # noqa: E402
from media_resolver import (  # noqa: E402, F401
    SPECIAL_TR_TTS,
    clean_tr_for_tts,
    load_media_manifest,
    resolve_word_media,
)

# Backwards-compatible aliases
load_media_lookup = load_media_manifest


def resolve_media(
    english: str,
    turkish: str,
    media_lookup: Optional[dict[str, dict[str, str]]] = None,
    media_key: Optional[str] = None,
) -> tuple[Optional[str], str, str, dict[str, int]]:
    return resolve_word_media(
        english=english,
        turkish=turkish,
        media_key=media_key,
        media_lookup=media_lookup,
    )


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


def import_deps_courses() -> None:
    init_db(engine)
    media_lookup = load_media_manifest()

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
                media_key = (row.get("media_key") or "").strip() or None
                unit = unit_map[unit_no]

                image_url, audio_en_url, audio_tr_url, flags = resolve_word_media(
                    english=english,
                    turkish=turkish,
                    media_key=media_key,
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
