from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

import pytest

from app.services.deps_pre_a1_hybrid_sentences import build_deps_pre_a1_hybrid_sentences
from app.services.deps_pre_a1_sentences_seed import validate_deps_pre_a1_pool
from app.services.practice_service import extract_required_words

REPO_ROOT = Path(__file__).resolve().parents[3]
PRE_A1_CSV = REPO_ROOT / "kurslar" / "Pre_A1" / "deps_pre_a1.csv"


def _load_pre_a1_words() -> list[tuple[int, int, str]]:
    with PRE_A1_CSV.open("r", encoding="utf-8-sig", newline="") as fp:
        return [
            (int(row["id"]), int(row["unit_no"]), row["word"].strip())
            for row in csv.DictReader(fp)
        ]


@pytest.fixture(scope="module")
def pre_a1_dataset():
    word_rows = _load_pre_a1_words()
    course_words = [w for _, _, w in word_rows]
    word_meta = {}
    for order_no, unit_no, w in word_rows:
        k = w.lower()
        if k not in word_meta:
            word_meta[k] = (unit_no, order_no)
    pool = build_deps_pre_a1_hybrid_sentences()
    return word_rows, course_words, word_meta, pool


def test_pool_passes_strict_validation_and_full_coverage(pre_a1_dataset):
    _word_rows, course_words, _word_meta, pool = pre_a1_dataset
    assert len(course_words) == 300
    assert len(pool) >= 5000

    report = validate_deps_pre_a1_pool(pool, course_words, min_sentences=5000)
    assert report["covered_words"] == 300
    assert report["total_words"] == 300


def test_zero_duplicates_formatting_and_unicode_bugs(pre_a1_dataset):
    _word_rows, _course_words, _word_meta, pool = pre_a1_dataset
    seen: set[str] = set()
    for en, tr, _kw in pool:
        assert en == en.strip() and "  " not in en, f"EN bosluk hatasi: {en!r}"
        assert tr == tr.strip() and "  " not in tr, f"TR bosluk hatasi: {tr!r}"
        assert "\u0307" not in tr, f"TR combining dot hatasi: {tr!r}"
        key = en.lower()
        assert key not in seen, f"Tekrarlanan cumle: {en!r}"
        seen.add(key)


def test_english_articles_and_turkish_vowel_harmony(pre_a1_dataset):
    _word_rows, _course_words, _word_meta, pool = pre_a1_dataset

    for en, tr, _kw in pool:
        toks_en = re.findall(r"[a-zA-Z']+", en.lower())
        for i in range(len(toks_en) - 1):
            w, nxt = toks_en[i], toks_en[i + 1]
            if w == "a" and nxt[0] in "aeiou" and not nxt.startswith(("uni", "use", "one", "eu")):
                pytest.fail(f"Ingilizce 'a' hatasi: '{w} {nxt}' -> {en}")
            if w == "an" and nxt[0] not in "aeiou" and nxt not in ("hour", "honest"):
                pytest.fail(f"Ingilizce 'an' hatasi: '{w} {nxt}' -> {en}")

        toks_tr = re.findall(
            r"[a-zA-ZçğıöşüÇĞIÖŞÜ]+",
            tr.replace("İ", "i").replace("I", "ı").lower(),
        )
        for i in range(1, len(toks_tr)):
            if toks_tr[i] in (
                "mı",
                "mi",
                "mu",
                "mü",
                "mıyım",
                "miyim",
                "muyum",
                "müyüm",
                "mısın",
                "misin",
                "musun",
                "müsün",
            ):
                prev = toks_tr[i - 1]
                if prev == "meşgul" and toks_tr[i].startswith("mü"):
                    continue
                vowels = [c for c in prev if c in "aeıioöuü"]
                if not vowels:
                    continue
                last_v = vowels[-1]
                exp = (
                    "mı"
                    if last_v in "aı"
                    else ("mi" if last_v in "ei" else ("mu" if last_v in "ou" else "mü"))
                )
                assert toks_tr[i].startswith(exp), (
                    f"TR unlu uyumu hatasi: '{prev} {toks_tr[i]}' (beklenen {exp}) -> {tr}"
                )


def test_progressive_difficulty_across_units(pre_a1_dataset):
    _word_rows, course_words, word_meta, pool = pre_a1_dataset
    by_unit: dict[int, list[int]] = defaultdict(list)

    max_words = 0
    for en, _tr, _kw in pool:
        req = extract_required_words(en, course_words)
        assert req, f"Gerekli kelimeler cikarilamadi: {en}"
        max_order = max(word_meta[t][1] for t in req if t in word_meta)
        unit_no = next(
            word_meta[t][0] for t in req if t in word_meta and word_meta[t][1] == max_order
        )
        wc = len(en.split())
        by_unit[unit_no].append(wc)
        if wc > max_words:
            max_words = wc

    avgs = {u: sum(by_unit[u]) / len(by_unit[u]) for u in range(1, 7)}
    for u in range(1, 6):
        assert avgs[u] < avgs[u + 1], (
            f"Unite ortalama uzunlugu artmiyor: Unit {u}={avgs[u]:.2f}, Unit {u+1}={avgs[u+1]:.2f}"
        )
    assert max_words >= 14


def test_sentence_unlocking_curve(pre_a1_dataset):
    _word_rows, course_words, _word_meta, pool = pre_a1_dataset
    req_lists = [extract_required_words(en, course_words) for en, _tr, _kw in pool]

    def unlocked_for(n: int) -> int:
        known = {w.lower() for w in course_words[:n]}
        return sum(1 for req in req_lists if all(tok in known for tok in req))

    assert unlocked_for(10) >= 10
    assert unlocked_for(50) >= 100
    assert unlocked_for(300) == len(pool)
