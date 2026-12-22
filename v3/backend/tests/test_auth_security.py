from __future__ import annotations

from app.models.entities import UserCourseProgress, UserWordProgress


def test_student_register_login_and_me(client, seed_course):
    seed_course()
    reg = client.post(
        "/api/auth/register",
        json={"username": "ali_student", "password": "pass1234", "role": "student"},
    )
    assert reg.status_code == 201
    assert reg.json()["requires_approval"] is False

    login = client.post(
        "/api/auth/login",
        json={"username": "ali_student", "password": "pass1234"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "ali_student"
    assert me.json()["role"] == "student"


def test_teacher_pending_approval_blocked_from_login(client):
    reg = client.post(
        "/api/auth/register",
        json={"username": "teacher_pending", "password": "pass1234", "role": "teacher"},
    )
    assert reg.status_code == 201
    assert reg.json()["requires_approval"] is True

    login = client.post(
        "/api/auth/login",
        json={"username": "teacher_pending", "password": "pass1234"},
    )
    assert login.status_code == 403


def test_student_registration_with_teacher_code(client, create_user):
    teacher = create_user(
        username="approved_teacher",
        role="teacher",
        approval_status="approved",
        teacher_code="AB123",
    )

    bad = client.post(
        "/api/auth/register",
        json={
            "username": "bad_code_student",
            "password": "pass1234",
            "role": "student",
            "teacher_code": "WRONG",
        },
    )
    assert bad.status_code == 400

    good = client.post(
        "/api/auth/register",
        json={
            "username": "good_code_student",
            "password": "pass1234",
            "role": "student",
            "teacher_code": "ab123",
        },
    )
    assert good.status_code == 201
    assert good.json()["assigned_teacher"] is True
    assert good.json()["user"]["assigned_teacher_id"] == teacher.id


def test_protected_endpoints_require_token_and_prevent_idor(
    client, db_session, create_user, auth_headers, seed_course
):
    course, _units, words = seed_course()
    user_a = create_user("user_a")
    user_b = create_user("user_b")

    # Token olmadan 401
    assert client.post("/api/study/start", json={"course_id": course.id}).status_code == 401
    assert client.post("/api/study/complete", json={"course_id": course.id, "completed_word_ids": [words[0].id]}).status_code == 401
    assert client.get(f"/api/courses/{course.id}/units").status_code == 401

    # User A istek gonderdiginde body'de sahte user_id gonderse bile sadece User A ilerler
    headers_a = auth_headers(user_a)
    res_start = client.post(
        "/api/study/start",
        headers=headers_a,
        json={"course_id": course.id, "user_id": user_b.id},
    )
    assert res_start.status_code == 200
    assert res_start.json()["items"][0]["logical_address"].startswith(f"{user_a.id}.")

    res_comp = client.post(
        "/api/study/complete",
        headers=headers_a,
        json={"course_id": course.id, "completed_word_ids": [words[0].id], "user_id": user_b.id},
    )
    assert res_comp.status_code == 200

    assert db_session.get(UserWordProgress, (user_a.id, words[0].id)) is not None
    assert db_session.get(UserWordProgress, (user_b.id, words[0].id)) is None
    assert db_session.get(UserCourseProgress, (user_b.id, course.id)) is None


def test_reset_progress_requires_correct_password_and_isolates_course(
    client, db_session, create_user, auth_headers, seed_course
):
    c1, _u1, w1 = seed_course(name="C1", slug="c1", words_per_unit=[[("sun", "gunes")]])
    c2, _u2, w2 = seed_course(name="C2", slug="c2", words_per_unit=[[("moon", "ay")]])
    user = create_user("reset_user", password="correct_password")
    headers = auth_headers(user)

    client.post("/api/study/start", headers=headers, json={"course_id": c1.id})
    client.post("/api/study/complete", headers=headers, json={"course_id": c1.id, "completed_word_ids": [w1[0].id]})
    # c1 %100 Kalici (rep >= 8) olmadan c2 kilitli oldugu icin ilerlemeyi tamamla
    db_session.get(UserWordProgress, (user.id, w1[0].id)).repetition_count = 8
    db_session.commit()
    client.post("/api/study/start", headers=headers, json={"course_id": c2.id})
    client.post("/api/study/complete", headers=headers, json={"course_id": c2.id, "completed_word_ids": [w2[0].id]})

    wrong = client.post(
        "/api/study/reset",
        headers=headers,
        json={"course_id": c1.id, "password": "wrong_password"},
    )
    assert wrong.status_code == 401
    assert db_session.get(UserWordProgress, (user.id, w1[0].id)) is not None

    ok = client.post(
        "/api/study/reset",
        headers=headers,
        json={"course_id": c1.id, "password": "correct_password"},
    )
    assert ok.status_code == 200
    assert db_session.get(UserWordProgress, (user.id, w1[0].id)) is None
    assert db_session.get(UserWordProgress, (user.id, w2[0].id)) is not None
