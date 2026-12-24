from __future__ import annotations

import argparse
import csv
import sys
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
from media_resolver import load_media_manifest, resolve_word_media  # noqa: E402


def _extract_row_word(row: dict[str, str]) -> str:
    return (row.get("word") or row.get("english") or "").strip()


def import_course_from_csv(
    csv_path: Path | str,
    slug: str,
    name: str,
    level: str,
    order_number: int,
    description: str = "",
    lock_units: bool = False,
    require_full_media: bool = False,
    report_missing: bool = False,
) -> dict[str, object]:
    """Verilen CSV dosyasını merkezi kurslar/media/ havuzunu kullanarak idempotent şekilde içe aktarır."""
    path = Path(csv_path)
    if not path.is_absolute():
        path = (REPO_ROOT / path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Kurs CSV bulunamadi: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    if not rows:
        raise ValueError(f"Kurs CSV bos: {path}")

    parsed_rows: list[dict[str, object]] = []
    seen_orders: set[int] = set()
    for idx, row in enumerate(rows, start=1):
        english = _extract_row_word(row)
        turkish = (row.get("turkish") or "").strip()
        if not english or not turkish:
            raise ValueError(f"Satir {idx}: 'word'/'english' veya 'turkish' bos olamaz.")

        unit_no_raw = (row.get("unit_no") or "").strip()
        if not unit_no_raw:
            raise ValueError(f"Satir {idx} ({english}): 'unit_no' bos olamaz.")
        unit_no = int(unit_no_raw)

        unit_name = (row.get("unit_name") or "").strip() or f"Unit {unit_no}"
        id_raw = (row.get("id") or "").strip()
        order_num = int(id_raw) if id_raw else idx
        if order_num in seen_orders:
            raise ValueError(f"Tekrarlanan kelime sira numarasi (id={order_num}): {english}")
        seen_orders.add(order_num)

        media_key: Optional[str] = (row.get("media_key") or "").strip() or None
        parsed_rows.append(
            {
                "order_num": order_num,
                "unit_no": unit_no,
                "unit_name": unit_name,
                "english": english,
                "turkish": turkish,
                "media_key": media_key,
            }
        )

    init_db(engine)
    media_lookup = load_media_manifest()

    with SessionLocal() as db:
        course = db.scalar(select(Course).where(Course.slug == slug))
        course_created = False
        if course is None:
            course = Course(
                name=name,
                slug=slug,
                level=level,
                description=description,
                order_number=order_number,
                lock_units=lock_units,
                is_published=True,
            )
            db.add(course)
            db.flush()
            course_created = True
        else:
            course.name = name
            course.level = level
            course.description = description
            course.order_number = order_number
            course.lock_units = lock_units
            course.is_published = True

        unit_defs: dict[int, str] = {}
        for item in parsed_rows:
            unit_defs.setdefault(int(item["unit_no"]), str(item["unit_name"]))

        unit_map: dict[int, Unit] = {}
        units_added = 0
        for uno in sorted(unit_defs):
            uname = unit_defs[uno]
            unit = db.scalar(
                select(Unit).where(
                    Unit.course_id == course.id,
                    Unit.order_number == uno,
                )
            )
            if unit is None:
                unit = Unit(
                    course_id=course.id,
                    name=uname,
                    stop_label=f"Stop {uno:02d}",
                    order_number=uno,
                )
                db.add(unit)
                db.flush()
                units_added += 1
            else:
                unit.name = uname
                unit.stop_label = f"Stop {uno:02d}"
            unit_map[uno] = unit

        words_added = 0
        words_updated = 0
        stats = {"local_img": 0, "local_en": 0, "local_tr": 0, "tts_en": 0, "tts_tr": 0}
        missing_media: list[tuple[str, list[str]]] = []

        for item in parsed_rows:
            order_num = int(item["order_num"])
            uno = int(item["unit_no"])
            english = str(item["english"])
            turkish = str(item["turkish"])
            media_key = item["media_key"]
            unit = unit_map[uno]

            image_url, audio_en_url, audio_tr_url, flags = resolve_word_media(
                english=english,
                turkish=turkish,
                media_key=str(media_key) if media_key else None,
                media_lookup=media_lookup,
            )
            for k, v in flags.items():
                stats[k] += v

            missing_types: list[str] = []
            if not flags["local_img"]:
                missing_types.append("img")
            if not flags["local_en"]:
                missing_types.append("en")
            if not flags["local_tr"]:
                missing_types.append("tr")
            if missing_types:
                missing_media.append((english, missing_types))

            existing = db.scalar(
                select(Word).where(
                    Word.course_id == course.id,
                    Word.order_number == order_num,
                )
            )
            if existing is None:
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
                existing.unit_id = unit.id
                existing.english = english
                existing.turkish = turkish
                existing.image_url = image_url
                existing.audio_en_url = audio_en_url
                existing.audio_tr_url = audio_tr_url
                words_updated += 1

        db.flush()

        valid_unit_orders = set(unit_defs.keys())
        existing_units = list(db.scalars(select(Unit).where(Unit.course_id == course.id)))
        units_deleted = 0
        for eu in existing_units:
            if eu.order_number not in valid_unit_orders:
                db.delete(eu)
                units_deleted += 1

        total = len(parsed_rows)
        if require_full_media and (
            stats["local_img"] != total
            or stats["local_en"] != total
            or stats["local_tr"] != total
        ):
            db.rollback()
            raise RuntimeError(
                f"Eksik yerel medya tespit edildi ({stats}, toplam={total}): {missing_media[:10]}"
            )

        db.commit()

        print(
            f"[{name}] kurs_yeni={int(course_created)}, unite_yeni={units_added}, "
            f"unite_silinen={units_deleted}, unite_toplam={len(unit_map)}, "
            f"kelime_yeni={words_added}, kelime_guncel={words_updated} | "
            f"gorsel={stats['local_img']}/{total}, en_mp3={stats['local_en']}/{total}, "
            f"en_tts={stats['tts_en']}, tr_mp3={stats['local_tr']}/{total}, tr_tts={stats['tts_tr']}"
        )
        if report_missing and missing_media:
            print(f"  Eksik medya bulunan kelimeler ({len(missing_media)}):")
            for eng, kinds in missing_media[:50]:
                print(f"    - {eng}: {', '.join(kinds)}")
            if len(missing_media) > 50:
                print(f"    ... ve {len(missing_media) - 50} kelime daha")

        return {
            "slug": slug,
            "name": name,
            "course_created": course_created,
            "units_added": units_added,
            "units_deleted": units_deleted,
            "units_total": len(unit_map),
            "words_added": words_added,
            "words_updated": words_updated,
            "words_total": total,
            "stats": stats,
            "missing_count": len(missing_media),
        }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Import or update any course from a CSV using the central kurslar/media pool."
    )
    parser.add_argument("--csv", required=True, help="CSV file path (absolute or repo-relative).")
    parser.add_argument("--slug", required=True, help="Course slug (unique).")
    parser.add_argument("--name", required=True, help="Display name of the course.")
    parser.add_argument("--level", required=True, help="CEFR level label (e.g. Pre-A1, A1, A2).")
    parser.add_argument("--order", required=True, type=int, help="Course display order number.")
    parser.add_argument("--description", default="", help="Optional course description.")
    lock_group = parser.add_mutually_exclusive_group()
    lock_group.add_argument("--lock-units", dest="lock_units", action="store_true", help="Lock units sequentially.")
    lock_group.add_argument("--unlocked", dest="lock_units", action="store_false", help="Keep all units unlocked.")
    parser.set_defaults(lock_units=False)
    parser.add_argument(
        "--require-full-media",
        action="store_true",
        help="Abort and rollback if any word lacks local img/en/tr media in kurslar/media/.",
    )
    parser.add_argument(
        "--report-missing",
        action="store_true",
        help="Print words missing local img/en/tr media in kurslar/media/.",
    )
    args = parser.parse_args()

    import_course_from_csv(
        csv_path=args.csv,
        slug=args.slug,
        name=args.name,
        level=args.level,
        order_number=args.order,
        description=args.description,
        lock_units=args.lock_units,
        require_full_media=args.require_full_media,
        report_missing=args.report_missing,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
