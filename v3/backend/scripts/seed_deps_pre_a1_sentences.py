from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal, engine, init_db  # noqa: E402
from app.models.entities import Course, Sentence, Word  # noqa: E402
from app.services.deps_pre_a1_hybrid_sentences import (  # noqa: E402
    build_deps_pre_a1_hybrid_sentences,
)
from app.services.deps_pre_a1_sentences_seed import (  # noqa: E402
    DEPS_PRE_A1_SENTENCES_POOL,
    validate_deps_pre_a1_pool,
)
from app.services.practice_service import extract_required_words, pick_default_key_word  # noqa: E402


def seed_deps_pre_a1_sentences() -> None:
    init_db(engine)

    with SessionLocal() as db:
        course = db.scalar(select(Course).where(Course.slug == "deps-pre-a1"))
        if course is None:
            raise RuntimeError("DEPS Pre-A1 kursu (slug='deps-pre-a1') bulunamadi.")

        words = list(
            db.scalars(
                select(Word)
                .where(Word.course_id == course.id)
                .order_by(Word.order_number.asc(), Word.id.asc())
            )
        )
        if not words:
            raise RuntimeError("DEPS Pre-A1 kursunda hic kelime bulunamadi.")

        course_words = [w.english for w in words]
        hybrid_pool = build_deps_pre_a1_hybrid_sentences()
        report = validate_deps_pre_a1_pool(hybrid_pool, course_words, min_sentences=1800)

        word_meta: dict[str, tuple[int, int]] = {}
        for w in words:
            k = w.english.strip().lower()
            if k not in word_meta:
                word_meta[k] = (w.unit_id, w.order_number)

        existing_map: dict[str, Sentence] = {
            s.english.strip().lower(): s
            for s in db.scalars(select(Sentence).where(Sentence.course_id == course.id))
        }

        prepared: list[tuple[int, int, int, str, str, str, str]] = []
        target_keys: set[str] = set()
        for idx, (english, turkish, key_word) in enumerate(hybrid_pool, start=1):
            req = extract_required_words(english, course_words)
            if not req:
                raise RuntimeError(f"Gereken kelimeler cikarilamadi: {english}")

            max_word_order = max(word_meta[tok][1] for tok in req if tok in word_meta)
            unit_id = next(
                word_meta[tok][0]
                for tok in req
                if tok in word_meta and word_meta[tok][1] == max_word_order
            )
            kw = key_word.strip() if key_word else (pick_default_key_word(req) or "")
            en_clean = english.strip()
            target_keys.add(en_clean.lower())
            prepared.append(
                (max_word_order, idx, unit_id, en_clean, turkish.strip(), kw, ",".join(req))
            )

        prepared.sort(key=lambda x: (x[0], x[1]))

        created = 0
        updated = 0
        deleted = 0

        for old_key, old_row in list(existing_map.items()):
            if old_key not in target_keys:
                db.delete(old_row)
                deleted += 1

        for order_idx, (_max_wo, _orig_idx, unit_id, en, tr, kw, req_csv) in enumerate(
            prepared, start=1
        ):
            key = en.lower()
            if key in existing_map:
                row = existing_map[key]
                row.unit_id = unit_id
                row.turkish = tr
                row.key_word = kw or None
                row.required_words = req_csv
                row.order_number = order_idx
                updated += 1
            else:
                db.add(
                    Sentence(
                        course_id=course.id,
                        unit_id=unit_id,
                        english=en,
                        turkish=tr,
                        key_word=kw or None,
                        required_words=req_csv,
                        order_number=order_idx,
                    )
                )
                created += 1

        db.commit()

        all_rows = list(
            db.scalars(
                select(Sentence)
                .where(Sentence.course_id == course.id)
                .order_by(Sentence.order_number.asc())
            )
        )
        print(
            f"DEPS Pre-A1 Hibrit Cumle Seed Tamamlandi: +{created} yeni, ~{updated} guncellendi, "
            f"-{deleted} silindi (Cekirdek: {len(DEPS_PRE_A1_SENTENCES_POOL)}, Toplam: {len(all_rows)})"
        )
        print(
            f"Kapsanan benzersiz Pre-A1 kelime: {report['covered_words']}/{report['total_words']}"
        )
        for n in [10, 20, 35, 50, 100, 150, 200, 250, len(words)]:
            known = {w.english.strip().lower() for w in words[:n]}
            cnt = sum(
                1
                for s in all_rows
                if all(t.strip() in known for t in s.required_words.split(",") if t.strip())
            )
            print(f"  Ilk {n:3d} kelime bilindiginde acilan cumle: {cnt}")


if __name__ == "__main__":
    seed_deps_pre_a1_sentences()
