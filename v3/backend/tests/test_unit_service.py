from __future__ import annotations

from app.models.entities import Unit, UserCourseProgress, UserWordProgress
from app.services.unit_service import (
    calc_unit_progress,
    get_course_units_status,
    get_repetition_stats,
    try_unlock_next_unit,
)


def test_two_tier_unit_progress_and_empty_unit(db_session, create_user, seed_course):
    user = create_user("unit_user")
    course, units, words = seed_course(
        words_per_unit=[
            [("one", "bir"), ("two", "iki"), ("three", "uc"), ("four", "dort")],
        ]
    )
    empty_unit = Unit(course_id=course.id, name="Empty Unit", stop_label="Stop 02", order_number=2)
    db_session.add(empty_unit)
    db_session.commit()

    # 2 goruldu (rep 4 ve rep 5), rep>=5 olan 1 mastered, 0 permanent (rep>=8)
    db_session.add(UserWordProgress(user_id=user.id, word_id=words[0].id, repetition_count=5, next_review_step=12))
    db_session.add(UserWordProgress(user_id=user.id, word_id=words[1].id, repetition_count=4, next_review_step=9))
    db_session.commit()

    prog1 = calc_unit_progress(db_session, user.id, units[0].id)
    assert prog1 == {
        "total": 4,
        "seen": 2,
        "mastered": 1,
        "permanent": 0,
        "seen_percentage": 50.0,
        "mastered_percentage": 25.0,
        "permanent_percentage": 0.0,
    }

    # Bir kelime Kalici (rep >= 8) oldugunda permanent=1 ve %25.0 olur
    db_session.get(UserWordProgress, (user.id, words[0].id)).repetition_count = 8
    db_session.commit()
    prog1_perm = calc_unit_progress(db_session, user.id, units[0].id)
    assert prog1_perm["permanent"] == 1
    assert prog1_perm["permanent_percentage"] == 25.0

    prog_empty = calc_unit_progress(db_session, user.id, empty_unit.id)
    assert prog_empty["seen_percentage"] == 100.0
    assert prog_empty["mastered_percentage"] == 100.0
    assert prog_empty["permanent_percentage"] == 100.0


def test_locked_course_progressive_unlock_rules(db_session, create_user, seed_course):
    """
    Kilitli kursta (Kalici = rep >= 8):
    - Unit 2, Unit 1 >= %25 Kalici olunca acilir.
    - Unit 3 (1->3), Unit 1 %100 Kalici VE Unit 2 >= %25 Kalici olmadan acilmaz.
    - Unit 4 (2->4), Unit 2 %100 Kalici VE Unit 3 >= %25 Kalici olmadan acilmaz.
    """
    user = create_user("lock_user")
    course, _units, words = seed_course(
        words_per_unit=[
            [("u1_a", "a"), ("u1_b", "b"), ("u1_c", "c"), ("u1_d", "d")],
            [("u2_a", "e"), ("u2_b", "f"), ("u2_c", "g"), ("u2_d", "h")],
            [("u3_a", "i"), ("u3_b", "j"), ("u3_c", "k"), ("u3_d", "l")],
            [("u4_a", "m"), ("u4_b", "n"), ("u4_c", "o"), ("u4_d", "p")],
        ],
        lock_units=True,
    )
    db_session.add(UserCourseProgress(user_id=user.id, course_id=course.id, current_step=1, max_open_unit_order=1))
    db_session.commit()

    # Baslangicta sadece Unit 1 acik
    status0 = get_course_units_status(db_session, user.id, course.id)
    assert [u["is_locked"] for u in status0] == [False, True, True, True]

    # Unit 1'in tumu rep=7 olsa bile henuz %25 Kalici (rep>=8) yok -> Unit 2 acilmamali
    for w in words[0:4]:
        db_session.add(UserWordProgress(user_id=user.id, word_id=w.id, repetition_count=7, next_review_step=20))
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is False

    # Unit 1'de 1/4 kelime (%25) rep=8 -> Unit 2 acilmali
    db_session.get(UserWordProgress, (user.id, words[0].id)).repetition_count = 8
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is True
    db_session.commit()

    status1 = get_course_units_status(db_session, user.id, course.id)
    assert [u["is_locked"] for u in status1] == [False, False, True, True]

    # Unit 2'de 1/4 kelime (%25) Kalici olsa bile Unit 1 %100 Kalici degil -> Unit 3 acilmamali (1->3)
    db_session.add(UserWordProgress(user_id=user.id, word_id=words[4].id, repetition_count=8, next_review_step=30))
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is False

    # Unit 1 %100 Kalici (4/4 rep=8) -> artik Unit 3 acilmali
    for w in words[1:4]:
        db_session.get(UserWordProgress, (user.id, w.id)).repetition_count = 8
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is True
    db_session.commit()

    status2 = get_course_units_status(db_session, user.id, course.id)
    assert [u["is_locked"] for u in status2] == [False, False, False, True]

    # Unit 3'te 1/4 kelime (%25) Kalici olsa bile Unit 2 %100 Kalici degil -> Unit 4 acilmamali (2->4)
    db_session.add(UserWordProgress(user_id=user.id, word_id=words[8].id, repetition_count=8, next_review_step=30))
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is False

    # Unit 2 kalan kelimeleri de rep=8 (%100 Kalici) -> Unit 4 acilmali
    for w in words[5:8]:
        db_session.add(UserWordProgress(user_id=user.id, word_id=w.id, repetition_count=8, next_review_step=30))
    db_session.commit()
    assert try_unlock_next_unit(db_session, user.id, course.id) is True
    db_session.commit()

    status3 = get_course_units_status(db_session, user.id, course.id)
    assert [u["is_locked"] for u in status3] == [False, False, False, False]


def test_unlocked_course_mode_opens_all_units(db_session, create_user, seed_course):
    user = create_user("open_user")
    course, _units, words = seed_course(
        words_per_unit=[
            [("a", "a")],
            [("b", "b")],
            [("c", "c")],
        ],
        lock_units=False,
    )
    db_session.add(UserWordProgress(user_id=user.id, word_id=words[0].id, repetition_count=1, next_review_step=2))
    db_session.commit()

    status = get_course_units_status(db_session, user.id, course.id)
    assert all(u["is_locked"] is False and u["status"] == "OPEN" for u in status)
    assert status[0]["progress"]["seen"] == 1
    assert status[1]["progress"]["seen"] == 0


def test_get_repetition_stats_three_tier_boundaries(db_session, create_user, seed_course):
    user = create_user("stats_tier_user")
    course, _units, words = seed_course(
        words_per_unit=[
            [("w1", "a"), ("w2", "b"), ("w3", "c"), ("w4", "d"), ("w5", "e")],
        ]
    )
    # Yeni (1-4): rep=1, rep=4 | Gelisen (5-7): rep=5, rep=7 | Kalici (8+): rep=8
    reps = [1, 4, 5, 7, 8]
    for w, rep in zip(words, reps):
        db_session.add(
            UserWordProgress(
                user_id=user.id, word_id=w.id, repetition_count=rep, next_review_step=rep + 1
            )
        )
    db_session.commit()

    stats = get_repetition_stats(db_session, user.id, course.id)
    assert stats["new_seen"] == 2
    assert stats["mid_level"] == 2
    assert stats["mastered"] == 1
    assert stats["total_seen"] == 5


def test_get_words_by_tier_endpoint_and_isolation(
    client, db_session, create_user, auth_headers, seed_course
):
    user1 = create_user("tier_user_1")
    user2 = create_user("tier_user_2")
    course, _units, words = seed_course(
        words_per_unit=[
            [("w1", "a1"), ("w2", "a2"), ("w3", "a3"), ("w4", "a4"), ("w5", "a5"), ("w6", "a6")],
        ]
    )
    # user1: rep 1,4 -> new; rep 5,7 -> mid; rep 8 -> mastered; w6 gorulmedi
    for w, rep in zip(words[:5], [1, 4, 5, 7, 8]):
        db_session.add(
            UserWordProgress(
                user_id=user1.id, word_id=w.id, repetition_count=rep, next_review_step=rep + 1
            )
        )
    # user2: sadece w6 rep=9 (izolasyon kontrolu)
    db_session.add(
        UserWordProgress(
            user_id=user2.id, word_id=words[5].id, repetition_count=9, next_review_step=20
        )
    )
    db_session.commit()

    h1 = auth_headers(user1)
    r_new = client.get(f"/api/courses/{course.id}/words-by-tier?tier=new", headers=h1)
    assert r_new.status_code == 200
    assert [w["english"] for w in r_new.json()["words"]] == ["w1", "w2"]

    r_mid = client.get(f"/api/courses/{course.id}/words-by-tier?tier=mid", headers=h1)
    assert r_mid.status_code == 200
    assert [w["english"] for w in r_mid.json()["words"]] == ["w3", "w4"]

    r_mastered = client.get(f"/api/courses/{course.id}/words-by-tier?tier=mastered", headers=h1)
    assert r_mastered.status_code == 200
    assert [w["english"] for w in r_mastered.json()["words"]] == ["w5"]

    r_bad = client.get(f"/api/courses/{course.id}/words-by-tier?tier=invalid", headers=h1)
    assert r_bad.status_code == 422

    h2 = auth_headers(user2)
    r_u2_new = client.get(f"/api/courses/{course.id}/words-by-tier?tier=new", headers=h2)
    assert r_u2_new.status_code == 200
    assert r_u2_new.json()["words"] == []
    r_u2_mast = client.get(f"/api/courses/{course.id}/words-by-tier?tier=mastered", headers=h2)
    assert [w["english"] for w in r_u2_mast.json()["words"]] == ["w6"]


def test_sequential_course_unlock_requires_100_percent_permanent(
    client, db_session, create_user, auth_headers, seed_course
):
    c1, _u1, w1 = seed_course(name="Course 1", slug="seq-c1", words_per_unit=[[("a1", "t1")]], lock_units=True)
    c2, _u2, w2 = seed_course(name="Course 2", slug="seq-c2", words_per_unit=[[("a2", "t2")]], lock_units=True)
    c3, _u3, _w3 = seed_course(name="Course 3", slug="seq-c3", words_per_unit=[[("a3", "t3")]], lock_units=True)
    c1.order_number = 1
    c2.order_number = 2
    c3.order_number = 3
    db_session.commit()

    student = create_user("seq_student", role="student")
    headers = auth_headers(student)

    # Baslangicta sadece c1 acik, c2 ve c3 kilitli
    res0 = client.get("/api/courses", headers=headers)
    assert res0.status_code == 200
    assert [c["is_locked"] for c in res0.json()["courses"]] == [False, True, True]

    assert client.post("/api/study/start", headers=headers, json={"course_id": c2.id}).status_code == 403
    assert client.post(
        "/api/study/complete",
        headers=headers,
        json={"course_id": c2.id, "completed_word_ids": [w2[0].id]},
    ).status_code == 403
    assert client.get(f"/api/courses/{c2.id}/units", headers=headers).status_code == 403
    assert client.get(f"/api/practice/sentences?course_id={c2.id}", headers=headers).status_code == 403
    assert client.patch("/api/user/settings", headers=headers, json={"active_course_id": c2.id}).status_code == 403

    # c1'deki kelime rep=7 iken c2 hala kilitli
    wp1 = UserWordProgress(user_id=student.id, word_id=w1[0].id, repetition_count=7, next_review_step=30)
    db_session.add(wp1)
    db_session.commit()
    assert client.get(f"/api/courses/{c2.id}/units", headers=headers).status_code == 403

    # c1 %100 Kalici (rep=8) -> c2 acilir, c3 hala kilitli
    wp1.repetition_count = 8
    db_session.commit()
    res1 = client.get("/api/courses", headers=headers)
    assert [c["is_locked"] for c in res1.json()["courses"]] == [False, False, True]
    assert client.get(f"/api/courses/{c2.id}/units", headers=headers).status_code == 200
    assert client.patch("/api/user/settings", headers=headers, json={"active_course_id": c2.id}).status_code == 200
    assert client.get(f"/api/courses/{c3.id}/units", headers=headers).status_code == 403

    # c2 %100 Kalici (rep=8) -> c3 acilir
    db_session.add(UserWordProgress(user_id=student.id, word_id=w2[0].id, repetition_count=8, next_review_step=30))
    db_session.commit()
    res2 = client.get("/api/courses", headers=headers)
    assert [c["is_locked"] for c in res2.json()["courses"]] == [False, False, False]
    assert client.get(f"/api/courses/{c3.id}/units", headers=headers).status_code == 200


def test_admin_bypasses_all_unit_and_course_locks(
    client, db_session, create_user, auth_headers, seed_course
):
    c1, u1, w1 = seed_course(
        name="C1",
        slug="adm-c1",
        words_per_unit=[[("w11", "t11")], [("w12", "t12")], [("w13", "t13")]],
        lock_units=True,
    )
    c2, _u2, _w2 = seed_course(
        name="C2",
        slug="adm-c2",
        words_per_unit=[[("w21", "t21")], [("w22", "t22")]],
        lock_units=True,
    )
    c3, u3, _w3 = seed_course(
        name="C3",
        slug="adm-c3",
        words_per_unit=[[("w31", "t31")], [("w32", "t32")], [("w33", "t33")]],
        lock_units=True,
    )
    c1.order_number = 1
    c2.order_number = 2
    c3.order_number = 3
    db_session.commit()

    student = create_user("lock_student", role="student")
    teacher = create_user("lock_teacher", role="teacher")
    admin = create_user("lock_admin", role="admin")

    # Ogrenci ve ogretmen icin C1 Unit 2 kilitli, C2/C3 kilitli
    for non_admin in (student, teacher):
        h = auth_headers(non_admin)
        assert client.post(
            "/api/study/start",
            headers=h,
            json={"course_id": c1.id, "unit_id": u1[1].id},
        ).status_code == 403
        assert client.post(
            "/api/study/complete",
            headers=h,
            json={"course_id": c1.id, "completed_word_ids": [w1[1].id]},
        ).status_code == 403
        assert client.get(f"/api/courses/{c2.id}/units", headers=h).status_code == 403
        assert client.get(f"/api/courses/{c3.id}/units", headers=h).status_code == 403

    # Admin tum kurs ve unitelerde kilitsiz calisir
    ha = auth_headers(admin)
    courses_res = client.get("/api/courses", headers=ha)
    assert courses_res.status_code == 200
    assert all(c["is_locked"] is False for c in courses_res.json()["courses"])

    units_res = client.get(f"/api/courses/{c3.id}/units", headers=ha)
    assert units_res.status_code == 200
    assert all(u["is_locked"] is False for u in units_res.json()["units"])

    assert client.patch("/api/user/settings", headers=ha, json={"active_course_id": c3.id}).status_code == 200
    start_res = client.post("/api/study/start", headers=ha, json={"course_id": c3.id, "unit_id": u3[2].id})
    assert start_res.status_code == 200
    assert start_res.json()["items"][0]["english"] == "w33"
