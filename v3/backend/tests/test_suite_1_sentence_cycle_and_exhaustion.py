from __future__ import annotations

from app.models.entities import Sentence, UserWordProgress, Word
from app.services.practice_service import generate_practice_sentences


def _seed_13_sentences(db_session, create_user, seed_course):
    user = create_user("cycle13_user")
    word_pairs = [
        ("hello", "merhaba"),
        ("hi", "selam"),
        ("I", "ben"),
        ("you", "sen"),
        ("want", "istemek"),
        ("water", "su"),
        ("food", "yiyecek"),
        ("have", "sahip olmak"),
        ("yes", "evet"),
        ("no", "hayir"),
        ("do", "yapmak"),
        ("take", "almak"),
    ]
    course, units, words = seed_course(words_per_unit=[word_pairs])
    unit_id = units[0].id

    # Tum 12 kelime rep=5 (cumle havuzuna acik)
    for w in words:
        db_session.add(
            UserWordProgress(
                user_id=user.id,
                word_id=w.id,
                repetition_count=5,
                next_review_step=12,
            )
        )

    sentences_data = [
        ("I want water.", "Su istiyorum.", "water", "i,want,water"),
        ("You want water.", "Sen su istiyorsun.", "water", "you,want,water"),
        ("Hello, I want water.", "Merhaba, su istiyorum.", "hello", "hello,i,want,water"),
        ("I want food.", "Yiyecek istiyorum.", "food", "i,want,food"),
        ("You want food.", "Sen yiyecek istiyorsun.", "food", "you,want,food"),
        ("I have water.", "Suyum var.", "water", "i,have,water"),
        ("I have food.", "Yiyecegim var.", "food", "i,have,food"),
        ("You have water.", "Senin suyun var.", "water", "you,have,water"),
        ("Hi, you have food.", "Selam, yiyecegin var.", "hi", "hi,you,have,food"),
        ("Yes, I have water.", "Evet, suyum var.", "yes", "yes,i,have,water"),
        ("No, I have food.", "Hayir, yiyecegim var.", "no", "no,i,have,food"),
        ("Do you want water?", "Su ister misin?", "do", "do,you,want,water"),
        ("Take water.", "Su al.", "take", "take,water"),
    ]
    created_sentences: list[Sentence] = []
    for idx, (en, tr, kw, req) in enumerate(sentences_data, start=1):
        s = Sentence(
            course_id=course.id,
            unit_id=unit_id,
            english=en,
            turkish=tr,
            key_word=kw,
            required_words=req,
            order_number=idx,
        )
        db_session.add(s)
        created_sentences.append(s)

    db_session.commit()
    return user, course, words, created_sentences


def test_13_unlocked_sentences_cover_all_13_without_repeat(db_session, create_user, seed_course):
    user, course, _words, created = _seed_13_sentences(db_session, create_user, seed_course)
    assert len(created) == 13

    # 1. istek: 8 benzersiz cumle gelmeli
    batch1 = generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert batch1["status"] == "success"
    assert batch1["unlocked_sentence_count"] == 13
    ids1 = [s["id"] for s in batch1["sentences"]]
    assert len(ids1) == 8
    assert len(set(ids1)) == 8

    # 2. istek: exclude_ids ile kalan 5 gorulmemis cumle gelmeli (toplam 13/13 benzersiz)
    batch2 = generate_practice_sentences(
        db_session, user.id, course.id, limit=8, exclude_ids=set(ids1)
    )
    assert batch2["status"] == "success"
    assert batch2["unlocked_sentence_count"] == 13
    ids2 = [s["id"] for s in batch2["sentences"]]
    assert len(ids2) == 5
    assert set(ids1).isdisjoint(set(ids2))
    assert len(set(ids1) | set(ids2)) == 13


def test_wrap_around_avoids_immediate_last_sentence_repeat(db_session, create_user, seed_course):
    user, course, _words, created = _seed_13_sentences(db_session, create_user, seed_course)
    all_ids = {s.id for s in created}

    # Tur tamamlandi, son gorulen cumle haric tutularak yeni tur acildiginda o cumle hemen donmemeli
    last_id = created[-1].id
    wrap = generate_practice_sentences(
        db_session, user.id, course.id, limit=8, exclude_ids={last_id}
    )
    wrap_ids = {s["id"] for s in wrap["sentences"]}
    assert len(wrap_ids) == 8
    assert last_id not in wrap_ids
    assert wrap_ids.issubset(all_ids)


def test_practice_endpoint_sanitizes_malformed_exclude_ids(
    client, db_session, create_user, auth_headers, seed_course
):
    user, course, _words, created = _seed_13_sentences(db_session, create_user, seed_course)
    headers = auth_headers(user)

    exclude_part = ",".join(str(s.id) for s in created[:8])
    res = client.get(
        f"/api/practice/sentences?course_id={course.id}&limit=8&exclude_ids={exclude_part},abc,-5,,999999",
        headers=headers,
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["unlocked_sentence_count"] == 13
    returned_ids = {s["id"] for s in payload["sentences"]}
    assert len(returned_ids) == 5
    assert returned_ids == {s.id for s in created[8:]}


def test_sentence_broken_asset_image_falls_back_to_valid_image(
    db_session, create_user, seed_course
):
    user = create_user("img_fallback_user")
    course, units, words = seed_course(
        words_per_unit=[[("water", "su"), ("apple", "elma")]]
    )
    # 'water' kirik dosya yoluna sahip, 'apple' gercekten diskte var olan bir dosya
    w_water = db_session.get(Word, words[0].id)
    w_apple = db_session.get(Word, words[1].id)
    w_water.image_url = "/assets/Pre_A1/media/images/nonexistent_99999.webp"
    w_apple.image_url = "/assets/Pre_A1/media/images/apple.webp"

    for w in (w_water, w_apple):
        db_session.add(
            UserWordProgress(
                user_id=user.id,
                word_id=w.id,
                repetition_count=5,
                next_review_step=10,
            )
        )

    db_session.add(
        Sentence(
            course_id=course.id,
            unit_id=units[0].id,
            english="Water and apple.",
            turkish="Su ve elma.",
            key_word="water",
            required_words="water,apple",
            image_url="/assets/Pre_A1/media/images/missing_sentence_img.webp",
            order_number=1,
        )
    )
    db_session.commit()

    res = generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert res["status"] == "success"
    assert len(res["sentences"]) == 1
    assert res["sentences"][0]["image_url"].split("?", 1)[0] == "/assets/Pre_A1/media/images/apple.webp"
    assert "?v=" in res["sentences"][0]["image_url"]


def test_multi_batch_full_cycle_for_17_and_25_unlocked_sentences(
    db_session, create_user, seed_course
):
    import pytest

    for total_sentences, expected_batch_sizes in [(17, [8, 8, 1]), (25, [8, 8, 8, 1])]:
        user = create_user(f"cycle_{total_sentences}_user")
        word_pairs = [(f"kw{i}", f"anlam{i}") for i in range(total_sentences)]
        course, units, words = seed_course(
            name=f"Cycle {total_sentences}",
            slug=f"cycle-{total_sentences}",
            words_per_unit=[word_pairs],
        )
        for idx, w in enumerate(words, start=1):
            db_session.add(
                UserWordProgress(
                    user_id=user.id,
                    word_id=w.id,
                    repetition_count=5 + (idx % 4),
                    next_review_step=20,
                )
            )
            db_session.add(
                Sentence(
                    course_id=course.id,
                    unit_id=units[0].id,
                    english=f"Sample sentence {idx} with {w.english}.",
                    turkish=f"Örnek cümle {idx}.",
                    key_word=w.english,
                    required_words=w.english.lower(),
                    order_number=idx,
                )
            )
        db_session.commit()

        seen_ids: set[int] = set()
        actual_sizes: list[int] = []
        for _ in expected_batch_sizes:
            res = generate_practice_sentences(
                db_session, user.id, course.id, limit=8, exclude_ids=seen_ids or None
            )
            assert res["status"] == "success"
            assert res["unlocked_sentence_count"] == total_sentences
            batch_ids = [s["id"] for s in res["sentences"]]
            assert seen_ids.isdisjoint(set(batch_ids))
            seen_ids.update(batch_ids)
            actual_sizes.append(len(batch_ids))

        assert actual_sizes == expected_batch_sizes
        assert len(seen_ids) == total_sentences
        assert pytest.approx(len(seen_ids)) == total_sentences


def test_backend_error_messages_use_proper_turkish_characters(
    client, create_user, auth_headers
):
    stu = create_user("tr_msg_stu", role="student")
    headers = auth_headers(stu)

    res_course = client.get("/api/courses/99999/stats", headers=headers)
    assert res_course.status_code == 404
    assert res_course.json()["detail"] == "Kurs bulunamadı."

    res_empty = client.post(
        "/api/study/complete",
        json={"course_id": 99999, "completed_word_ids": []},
        headers=headers,
    )
    assert res_empty.status_code == 404

    res_unauth = client.get("/api/auth/me")
    assert res_unauth.status_code == 401

    res_login = client.post(
        "/api/auth/login", json={"username": "tr_msg_stu", "password": "wrong"}
    )
    assert res_login.status_code == 401
    assert res_login.json()["detail"] == "Kullanıcı adı veya şifre hatalı."
