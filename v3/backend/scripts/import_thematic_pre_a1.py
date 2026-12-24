from __future__ import annotations

import csv
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
REPO_ROOT = BACKEND_DIR.parent.parent

for p in (str(SCRIPT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from import_course_csv import import_course_from_csv  # noqa: E402

COURSE_SLUG = "tematik-pre-a1"
COURSE_NAME = "Tematik Pre-A1"
COURSE_LEVEL = "Pre-A1"
COURSE_ORDER = 4
COURSE_DESCRIPTION = (
    "300 Pre-A1 kelimesinin 17 gerçek tematik kategoriye "
    "(Selamlaşma, Aile, Yiyecek, Hayvanlar, Vücut, Ev, Okul, Şehir, Renkler, Sayılar, Zaman, Duygular, Sıfatlar, Fiiller, Zamirler, Bağlaçlar) "
    "ayrılmış serbest çalışma kursu"
)
CSV_PATH = REPO_ROOT / "kurslar" / "Tematik_Pre_A1" / "tematik_pre_a1.csv"


def import_thematic_pre_a1() -> None:
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Tematik Pre-A1 CSV bulunamadi: {CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    if len(rows) != 300:
        raise ValueError(f"Beklenen 300 kelime, bulunan: {len(rows)}")

    seen_words: set[str] = set()
    for row in rows:
        w = row["word"].strip().lower()
        if w in seen_words:
            raise ValueError(f"Tekrarlanan kelime tespit edildi: {row['word']}")
        seen_words.add(w)

    import_course_from_csv(
        csv_path=CSV_PATH,
        slug=COURSE_SLUG,
        name=COURSE_NAME,
        level=COURSE_LEVEL,
        order_number=COURSE_ORDER,
        description=COURSE_DESCRIPTION,
        lock_units=False,
        require_full_media=True,
    )


if __name__ == "__main__":
    import_thematic_pre_a1()
