from __future__ import annotations

from app.models.entities import UserCourseProgress, UserWordProgress
from app.services.srs_engine import complete_session, start_session
from app.services.unit_service import get_repetition_stats, get_words_by_tier


def test_complete_session_rejects_empty_word_ids(client, create_user, auth_headers, seed_course):
    user = create_user("empty_complete_user")
    course, _units, words = seed_course()
    headers = auth_headers(user)

    start_res = client.post("/api/study/start", json={"course_id": course.id}, headers=headers)
    assert start_res.status_code == 200
    assert start_res.json()["current_step"] == 1

    bad_res = client.post(
        "/api/study/complete",
        json={"course_id": course.id, "completed_word_ids": [], "expected_step": 1},
        headers=headers,
    )
    assert bad_res.status_code == 400

    # Step 1'de kalmis olmali
    stats_res = client.get(f"/api/courses/{course.id}/stats", headers=headers)
    assert stats_res.status_code == 200
    assert stats_res.json()["current_step"] == 1
    assert stats_res.json()["total_seen"] == 0
    assert words[0].id > 0


def test_progressive_unit_unlock_from_unit1_to_unit3(db_session, create_user, seed_course):
    user = create_user("unit_unlock_seq_user")
    course, units, words = seed_course(
        words_per_unit=[
            [("u1w1", "k1"), ("u1w2", "k2")],
            [("u2w1", "k3"), ("u2w2", "k4")],
            [("u3w1", "k5"), ("u3w2", "k6")],
        ],
        lock_units=True,
    )

    prog = UserCourseProgress(user_id=user.id, course_id=course.id, current_step=1, max_open_unit_order=1)
    db_session.add(prog)
    db_session.commit()

    # Unit 1'den 1 kelime rep=7 -> henuz %0 Kalici (esik >=8), Unit 2 kilitli kalmali
    db_session.add(
        UserWordProgress(
            user_id=user.id, word_id=words[0].id, repetition_count=7, next_review_step=1
        )
    )
    db_session.commit()

    res1 = complete_session(db_session, user.id, course.id, [words[0].id], expected_step=1)
    # rep=8'e cikti -> Unit 1 %50 Kalici (>= %25) -> Unit 2 acilmali!
    assert res1["unlocked_next_unit"] is True
    db_session.refresh(prog)
    assert prog.max_open_unit_order == 2

    # Unit 2'den 1 kelime rep=8 (%50 Kalici), ama Unit 1 hala %50 Kalici -> Unit 3 acilmamali!
    db_session.add(
        UserWordProgress(
            user_id=user.id, word_id=words[2].id, repetition_count=7, next_review_step=2
        )
    )
    db_session.commit()
    res2 = complete_session(db_session, user.id, course.id, [words[2].id], expected_step=2)
    assert res2["unlocked_next_unit"] is False
    db_session.refresh(prog)
    assert prog.max_open_unit_order == 2

    # Unit 1'in 2. kelimesi rep=8 olunca Unit 1 %100 + Unit 2 %50 -> Unit 3 acilmali!
    db_session.add(
        UserWordProgress(
            user_id=user.id, word_id=words[1].id, repetition_count=7, next_review_step=3
        )
    )
    db_session.commit()
    res3 = complete_session(db_session, user.id, course.id, [words[1].id], expected_step=3)
    assert res3["unlocked_next_unit"] is True
    db_session.refresh(prog)
    assert prog.max_open_unit_order == 3
    assert units[2].order_number == 3


def test_words_by_tier_stop_label_uses_unit_order_and_stats_progress_pct(
    db_session, create_user, seed_course
):
    user = create_user("tier_label_user")
    course, units, words = seed_course(
        words_per_unit=[
            [("w1", "t1"), ("w2", "t2")],
            [("w3", "t3"), ("w4", "t4")],
        ]
    )
    # Unit 2'nin stop_label'ini bos birak ki fallback test edilsin
    units[1].stop_label = None
    db_session.add(
        UserWordProgress(
            user_id=user.id, word_id=words[2].id, repetition_count=3, next_review_step=5
        )
    )
    db_session.commit()

    tier_words = get_words_by_tier(db_session, user.id, course.id, "new")
    assert len(tier_words) == 1
    assert tier_words[0]["order_number"] == 3
    # Eskiden yanlislikla Stop 03 donuyordu; artik Unit.order_number (Stop 02) donmeli
    assert tier_words[0]["stop_label"] == "Stop 02"

    stats = get_repetition_stats(db_session, user.id, course.id)
    assert stats["total_words"] == 4
    assert stats["total_seen"] == 1
    assert stats["progress_percentage"] == 25.0


def test_manual_unit_study_and_continuous_mode_interplay(db_session, create_user, seed_course):
    user = create_user("manual_unit_user")
    course, units, _words = seed_course(
        words_per_unit=[
            [("a1", "t1"), ("a2", "t2"), ("a3", "t3")],
            [("b1", "t4")],
        ],
        lock_units=False,
    )

    # Manuel olarak Unit 2'de calis
    s1 = start_session(db_session, user.id, course.id, unit_id=units[1].id)
    assert [c["english"] for c in s1["items"]] == ["b1"]
    complete_session(
        db_session,
        user.id,
        course.id,
        [s1["items"][0]["word_id"]],
        expected_step=s1["current_step"],
        unit_id=units[1].id,
    )

    # Surekli moda gec: step 2'de b1 tekrar + Unit 1 gorulmemis kelimeler korunmali
    s2 = start_session(db_session, user.id, course.id, unit_id=None)
    assert any(c["english"] == "b1" and c["type"] == "REVIEW" for c in s2["items"])
