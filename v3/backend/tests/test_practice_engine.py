from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.models.entities import Sentence, UserWordProgress
from app.services.deps_pre_a1_hybrid_sentences import build_deps_pre_a1_hybrid_sentences
from app.services.deps_pre_a1_sentences_seed import (
    DEPS_PRE_A1_SENTENCES_POOL,
    validate_deps_pre_a1_pool,
)
from app.services.practice_service import (
    extract_required_words,
    generate_practice_sentences,
    translate_with_cache,
)


def test_insufficient_vocabulary_returns_explicit_status(db_session, create_user, seed_course):
    user = create_user("practice_empty_user")
    course, _units, _words = seed_course()

    res = generate_practice_sentences(db_session, user.id, course.id, limit=5)
    assert res["status"] == "insufficient_vocabulary"
    assert res["unlocked_sentence_count"] == 0
    assert res["sentences"] == []


def test_translation_cache_prevents_duplicate_external_calls(db_session):
    calls = {"count": 0}

    def fake_translator(text: str) -> str:
        calls["count"] += 1
        return f"TR:{text}"

    t1 = translate_with_cache(db_session, "I eat an apple.", translator_fn=fake_translator)
    t2 = translate_with_cache(db_session, "I eat an apple.", translator_fn=fake_translator)
    assert t1 == "TR:I eat an apple."
    assert t2 == "TR:I eat an apple."
    assert calls["count"] == 1


def test_extract_required_words_handles_inflections_and_phrases():
    course_words = [
        "I",
        "she",
        "eat",
        "a",
        "apple",
        "go",
        "to",
        "school",
        "turn on",
        "computer",
        "thank you",
        "don't",
    ]
    req1 = extract_required_words("She eats an apple.", course_words)
    assert req1 == ["she", "eat", "a", "apple"]

    req2 = extract_required_words("She turns on the computer, thank you!", course_words)
    assert set(req2) == {"turn on", "she", "computer", "thank you"}


def test_static_sentence_progressive_unlock_by_known_words(db_session, create_user, seed_course):
    user = create_user("prog_unlock_user")
    course, units, words = seed_course(
        words_per_unit=[[
            ("I", "ben"),
            ("want", "istemek"),
            ("water", "su"),
            ("apple", "elma"),
        ]]
    )
    unit_id = units[0].id

    db_session.add_all(
        [
            Sentence(
                course_id=course.id,
                unit_id=unit_id,
                english="I want water.",
                turkish="Su istiyorum.",
                key_word="water",
                required_words="i,want,water",
                order_number=1,
            ),
            Sentence(
                course_id=course.id,
                unit_id=unit_id,
                english="I want an apple.",
                turkish="Bir elma istiyorum.",
                key_word="apple",
                required_words="i,want,apple",
                order_number=2,
            ),
            Sentence(
                course_id=course.id,
                unit_id=unit_id,
                english="I want water and an apple.",
                turkish="Su ve elma istiyorum.",
                key_word="apple",
                required_words="i,want,water,apple",
                order_number=3,
            ),
        ]
    )
    db_session.commit()

    # Ilk 3 kelime esik altinda (rep=4) iken cumle havuzu acilmaz
    prog_rows = []
    for w in words[:3]:
        row = UserWordProgress(
            user_id=user.id, word_id=w.id, repetition_count=4, next_review_step=10
        )
        prog_rows.append(row)
        db_session.add(row)
    db_session.commit()

    res0 = generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert res0["status"] == "insufficient_vocabulary"
    assert res0["unlocked_sentence_count"] == 0

    # Ilk 3 kelime 5. tekrara (rep=5) ulasinca sadece 1 cumle acilir
    for row in prog_rows:
        row.repetition_count = 5
    db_session.commit()

    res1 = generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert res1["status"] == "success"
    assert res1["unlocked_sentence_count"] == 1
    assert res1["total_sentence_count"] == 3
    assert [s["english"] for s in res1["sentences"]] == ["I want water."]

    # 4. kelime ('apple') 5. tekrara (rep=5) ulasinca 2 cumle daha acilir -> toplam 3 cumle
    db_session.add(
        UserWordProgress(
            user_id=user.id, word_id=words[3].id, repetition_count=5, next_review_step=12
        )
    )
    db_session.commit()

    res2 = generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert res2["status"] == "success"
    assert res2["unlocked_sentence_count"] == 3
    assert len(res2["sentences"]) == 3


def test_deps_pre_a1_seed_pool_integrity_and_strict_vocab():
    csv_path = Path(__file__).resolve().parents[3] / "kurslar" / "Pre_A1" / "deps_pre_a1.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        pre_a1_words = [row["word"].strip() for row in csv.DictReader(f)]

    core_report = validate_deps_pre_a1_pool(DEPS_PRE_A1_SENTENCES_POOL, pre_a1_words, min_sentences=300)
    assert core_report["total_sentences"] >= 300
    assert core_report["covered_words"] == 300

    hybrid_1 = build_deps_pre_a1_hybrid_sentences()
    hybrid_2 = build_deps_pre_a1_hybrid_sentences()
    assert hybrid_1 == hybrid_2  # deterministik uretim

    hybrid_report = validate_deps_pre_a1_pool(hybrid_1, pre_a1_words, min_sentences=1800)
    assert hybrid_report["total_sentences"] >= 1800
    assert hybrid_report["covered_words"] == 300
    assert hybrid_report["unlock_counts"][10] >= 8
    assert hybrid_report["unlock_counts"][300] == hybrid_report["total_sentences"]


def test_admin_sentence_crud_and_bulk_import(client, create_user, auth_headers, seed_course):
    admin = create_user("admin_sent", role="admin")
    course, units, _ = seed_course(
        words_per_unit=[[("I", "ben"), ("want", "istemek"), ("water", "su"), ("milk", "sut")]]
    )
    headers = auth_headers(admin)

    # Tekil ekle -> required_words otomatik cikmali
    c_res = client.post(
        f"/api/admin/courses/{course.id}/sentences",
        json={"english": "I want water.", "turkish": "Su istiyorum.", "unit_id": units[0].id},
        headers=headers,
    )
    assert c_res.status_code == 201
    sent_id = c_res.json()["sentence"]["id"]
    assert c_res.json()["sentence"]["required_words"] == "i,want,water"

    # Toplu ekle
    b_res = client.post(
        f"/api/admin/courses/{course.id}/sentences/bulk",
        json={"lines_text": "I want milk. - Süt istiyorum.\ninvalid_line"},
        headers=headers,
    )
    assert b_res.status_code == 201
    assert b_res.json()["created_count"] == 1
    assert b_res.json()["skipped_count"] == 1

    # Listele & ara
    l_res = client.get(f"/api/admin/courses/{course.id}/sentences?q=milk", headers=headers)
    assert l_res.status_code == 200
    assert len(l_res.json()["sentences"]) == 1

    # Guncelle
    u_res = client.put(
        f"/api/admin/sentences/{sent_id}",
        json={"english": "I want milk.", "turkish": "Süt istiyorum."},
        headers=headers,
    )
    assert u_res.status_code == 200
    assert u_res.json()["sentence"]["required_words"] == "i,want,milk"

    # Yedekleme icinde sentences olmali
    bkp = client.get("/api/admin/backup/download", headers=headers)
    assert bkp.status_code == 200
    parsed = json.loads(bkp.text)
    assert len(parsed["sentences"]) == 2

    # Sil
    d_res = client.delete(f"/api/admin/sentences/{sent_id}", headers=headers)
    assert d_res.status_code == 200


def test_fibonacci_sentence_selector_prioritizes_fresh_words_and_diversity(
    db_session, create_user, seed_course
):
    random.seed(42)
    user = create_user("fib_sel_user")
    mastered_words = [(f"mword{i}", f"kelime{i}") for i in range(10)]
    mid_words = [(f"midword{i}", f"orta{i}") for i in range(3)]
    fresh_mid_word = [("freshword", "taze")]
    new_only_word = [("newonly", "yeni")]
    course, units, words = seed_course(
        words_per_unit=[mastered_words + mid_words + fresh_mid_word + new_only_word]
    )
    unit_id = units[0].id
    now = datetime.now(timezone.utc)

    # 10 kalici kelime (rep=11, her biri 4 cumle -> 40 cumle)
    # 3 orta-ileri kelime (rep=7, her biri 2 cumle -> 6 cumle)
    # 1 havuza yeni giren kelime (rep=5, sadece 2 cumle)
    # 1 esik alti kelimesi (rep=4, 2 cumle -> havuza HIC girmemeli)
    sentences_to_add = []
    order_no = 1
    for i in range(10):
        w = words[i]
        db_session.add(
            UserWordProgress(
                user_id=user.id,
                word_id=w.id,
                repetition_count=11,
                next_review_step=90,
                first_learned_at=now - timedelta(days=20),
                last_updated=now - timedelta(days=10),
            )
        )
        for j in range(4):
            sentences_to_add.append(
                Sentence(
                    course_id=course.id,
                    unit_id=unit_id,
                    english=f"Old sentence {i} {j} with {w.english}.",
                    turkish=f"Eski cumle {i} {j}.",
                    key_word=w.english,
                    required_words=w.english,
                    order_number=order_no,
                )
            )
            order_no += 1

    for i in range(10, 13):
        w = words[i]
        db_session.add(
            UserWordProgress(
                user_id=user.id,
                word_id=w.id,
                repetition_count=7,
                next_review_step=25,
                first_learned_at=now - timedelta(days=8),
                last_updated=now - timedelta(days=3),
            )
        )
        for j in range(2):
            sentences_to_add.append(
                Sentence(
                    course_id=course.id,
                    unit_id=unit_id,
                    english=f"Mid sentence {i} {j} with {w.english}.",
                    turkish=f"Orta cumle {i} {j}.",
                    key_word=w.english,
                    required_words=w.english,
                    order_number=order_no,
                )
            )
            order_no += 1

    fw = words[13]
    db_session.add(
        UserWordProgress(
            user_id=user.id,
            word_id=fw.id,
            repetition_count=5,
            next_review_step=12,
            first_learned_at=now - timedelta(days=4),
            last_updated=now,
        )
    )
    for j in range(2):
        sentences_to_add.append(
            Sentence(
                course_id=course.id,
                unit_id=unit_id,
                english=f"Fresh mid sentence {j} with {fw.english}.",
                turkish=f"Taze orta cumle {j}.",
                key_word=fw.english,
                required_words=fw.english,
                order_number=order_no,
            )
        )
        order_no += 1

    nw = words[14]
    db_session.add(
        UserWordProgress(
            user_id=user.id,
            word_id=nw.id,
            repetition_count=4,
            next_review_step=8,
            first_learned_at=now,
            last_updated=now,
        )
    )
    for j in range(2):
        sentences_to_add.append(
            Sentence(
                course_id=course.id,
                unit_id=unit_id,
                english=f"New only sentence {j} with {nw.english}.",
                turkish=f"Sadece yeni cumle {j}.",
                key_word=nw.english,
                required_words=nw.english,
                order_number=order_no,
            )
        )
        order_no += 1

    db_session.add_all(sentences_to_add)
    db_session.commit()

    fresh_hits = 0
    mid_hits = 0
    mastered_hits = 0
    unique_kw_counts = []

    for _ in range(20):
        res = generate_practice_sentences(db_session, user.id, course.id, limit=8)
        assert res["status"] == "success"
        sents = res["sentences"]
        assert len(sents) == 8

        kws = [s["key_word"] for s in sents]
        assert "newonly" not in kws
        unique_kw_counts.append(len(set(kws)))
        if "freshword" in kws:
            fresh_hits += 1
        mid_hits += sum(1 for k in kws if k.startswith("midword"))
        mastered_hits += sum(1 for k in kws if k.startswith("mword"))

    # Orta katmana yeni giren kelime (rep=3) %100 oturumlarda garantili görünür
    assert fresh_hits == 20
    # Her oturumda en az 6 farkli key_word (cesitlilik)
    assert min(unique_kw_counts) >= 6
    # Orta seviye (rep=5) kelime basina dusen gosterim > kalici (rep=9) kelime basina dusen gosterim
    assert (mid_hits / 3.0) > (mastered_hits / 10.0)
    # Kalici kelimeler tamamen kaybolmaz (sonsuz pekistirme)
    assert mastered_hits > 0


def test_deps_pre_a1_1_by_1_word_unlock_density():
    csv_path = Path(__file__).resolve().parents[3] / "kurslar" / "Pre_A1" / "deps_pre_a1.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        pre_a1_words = [row["word"].strip() for row in csv.DictReader(f)]

    hybrid = build_deps_pre_a1_hybrid_sentences()
    reqs = [set(extract_required_words(en, pre_a1_words)) for en, _tr, _kw in hybrid]

    known: set[str] = set()
    prev = 0
    immediate_unlock_words = 0
    for idx, word in enumerate(pre_a1_words, start=1):
        known.add(word.lower())
        cur = sum(1 for r in reqs if r.issubset(known))
        if idx >= 6 and cur > prev:
            immediate_unlock_words += 1
        prev = cur

    # #6..300 arasi 295 kelimeden en az 280'i ogrenildigi anda >=1 yeni cumle acmali
    assert immediate_unlock_words >= 280
