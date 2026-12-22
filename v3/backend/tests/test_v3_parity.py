from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Course, Message, UserWordProgress


def test_user_settings_persistence_and_course_validation(
    client: TestClient,
    create_user,
    auth_headers,
    seed_course,
) -> None:
    user = create_user(username="settings_stu", role="student")
    course, _, _ = seed_course(name="Course Settings", slug="course-settings")
    headers = auth_headers(user)

    get_res = client.get("/api/user/settings", headers=headers)
    assert get_res.status_code == 200
    data = get_res.json()
    assert data["theme"] == "paper"
    assert data["auto_play"] is True
    assert data["daily_goal"] == 10

    patch_res = client.patch(
        "/api/user/settings",
        json={
            "theme": "night",
            "accent_id": "park",
            "auto_play": False,
            "show_images": False,
            "audio_speed": 0.85,
            "daily_goal": 25,
            "avatar": "🦁",
            "active_course_id": course.id,
        },
        headers=headers,
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["theme"] == "night"
    assert updated["accent_id"] == "park"
    assert updated["auto_play"] is False
    assert updated["show_images"] is False
    assert updated["audio_speed"] == 0.85
    assert updated["daily_goal"] == 25
    assert updated["avatar"] == "🦁"
    assert updated["active_course_id"] == course.id

    bad_course = client.patch(
        "/api/user/settings",
        json={"active_course_id": 99999},
        headers=headers,
    )
    assert bad_course.status_code == 404


def test_messages_read_all(
    client: TestClient,
    create_user,
    auth_headers,
    db_session: Session,
) -> None:
    stu = create_user(username="inbox_stu", role="student")
    db_session.add_all(
        [
            Message(recipient_id=stu.id, subject="S1", body="B1", message_type="info"),
            Message(recipient_id=stu.id, subject="S2", body="B2", message_type="warning"),
        ]
    )
    db_session.commit()

    headers = auth_headers(stu)
    before = client.get("/api/messages/inbox", headers=headers)
    assert before.status_code == 200
    assert before.json()["unread_count"] == 2

    res = client.post("/api/messages/read-all", headers=headers)
    assert res.status_code == 200
    assert res.json()["marked_count"] == 2

    after = client.get("/api/messages/inbox", headers=headers)
    assert after.json()["unread_count"] == 0


def test_admin_word_search_logs_and_safe_db_viewer(
    client: TestClient,
    create_user,
    auth_headers,
    seed_course,
) -> None:
    admin = create_user(username="admin_search", role="admin")
    stu = create_user(username="stu_to_log", role="student")
    course, _, _ = seed_course(
        name="Search Course",
        slug="search-course",
        words_per_unit=[[("umbrella", "semsiye"), ("bus", "otobus")]],
    )
    headers = auth_headers(admin)

    res = client.get(f"/api/admin/words/search?q=sems&course_id={course.id}", headers=headers)
    assert res.status_code == 200
    words = res.json()["words"]
    assert len(words) == 1
    assert words[0]["english"] == "umbrella"
    assert words[0]["course_name"] == "Search Course"

    # Trigger an admin log entry via role change
    client.put(f"/api/admin/users/{stu.id}/role", json={"role": "teacher"}, headers=headers)
    logs_res = client.get("/api/admin/logs?limit=10", headers=headers)
    assert logs_res.status_code == 200
    actions = [item["action"] for item in logs_res.json()["logs"]]
    assert "change_role" in actions

    # DB viewer security
    tables_res = client.get("/api/admin/db/tables", headers=headers)
    assert tables_res.status_code == 200
    assert any(t["name"] == "users" for t in tables_res.json()["tables"])

    users_table = client.get("/api/admin/db/tables/users", headers=headers)
    assert users_table.status_code == 200
    assert "password_hash" not in users_table.json()["columns"]
    assert "password_hash" not in users_table.text

    invalid_table = client.get("/api/admin/db/tables/nonexistent", headers=headers)
    assert invalid_table.status_code == 404


def test_admin_backup_create_preview_restore_upload_and_delete(
    client: TestClient,
    create_user,
    auth_headers,
    seed_course,
    db_session: Session,
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.setattr("app.routers.admin._backups_dir", lambda: tmp_path)

    admin = create_user(username="admin_bkp2", role="admin")
    course, _, _ = seed_course(
        name="Backup Course",
        slug="backup-course",
        words_per_unit=[[("ticket", "bilet")]],
    )
    headers = auth_headers(admin)

    create_res = client.post("/api/admin/backup/create", headers=headers)
    assert create_res.status_code == 201
    bkp_id = create_res.json()["backup"]["id"]

    list_res = client.get("/api/admin/backup/list", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()["backups"]) == 1
    assert list_res.json()["backups"][0]["exists"] is True

    prev_res = client.get(f"/api/admin/backup/{bkp_id}/preview", headers=headers)
    assert prev_res.status_code == 200
    assert prev_res.json()["courses_count"] == 1
    assert prev_res.json()["words_count"] == 1

    dl_res = client.get(f"/api/admin/backup/{bkp_id}/download", headers=headers)
    assert dl_res.status_code == 200
    backup_json = json.loads(dl_res.text)

    # Delete course and restore from server backup
    assert client.delete(f"/api/admin/courses/{course.id}", headers=headers).status_code == 200
    assert db_session.scalar(select(Course).where(Course.slug == "backup-course")) is None

    restore_res = client.post(f"/api/admin/backup/{bkp_id}/restore", headers=headers)
    assert restore_res.status_code == 200
    assert restore_res.json()["summary"]["added_courses"] == 1
    assert restore_res.json()["summary"]["added_words"] == 1
    assert db_session.scalar(select(Course).where(Course.slug == "backup-course")) is not None

    # Restore-upload is idempotent merge
    up_res = client.post(
        "/api/admin/backup/restore-upload",
        json={"backup_data": backup_json, "mode": "merge"},
        headers=headers,
    )
    assert up_res.status_code == 200
    assert up_res.json()["summary"]["added_courses"] == 0

    del_res = client.delete(f"/api/admin/backup/{bkp_id}", headers=headers)
    assert del_res.status_code == 200
    assert len(client.get("/api/admin/backup/list", headers=headers).json()["backups"]) == 0


def test_teacher_activity_trend_leaderboard_detail_notes_and_goals(
    client: TestClient,
    create_user,
    auth_headers,
    seed_course,
    db_session: Session,
) -> None:
    teacher = create_user(username="tch_full", role="teacher", teacher_code="TF100")
    s_active = create_user(username="stu_active", role="student")
    s_risk = create_user(username="stu_risk", role="student")
    s_other = create_user(username="stu_other", role="student")

    now = datetime.now(timezone.utc)
    s_active.assigned_teacher_id = teacher.id
    s_active.last_login = now - timedelta(hours=3)
    s_risk.assigned_teacher_id = teacher.id
    s_risk.last_login = now - timedelta(days=10)
    db_session.commit()

    _, _, words = seed_course(
        name="Teacher Course",
        slug="teacher-course",
        words_per_unit=[[("sun", "gunes"), ("moon", "ay")]],
    )
    db_session.add(
        UserWordProgress(
            user_id=s_active.id,
            word_id=words[0].id,
            repetition_count=8,
            next_review_step=30,
            first_learned_at=now,
            last_updated=now,
        )
    )
    db_session.commit()

    headers = auth_headers(teacher)

    # Students summary + risk filter
    all_res = client.get("/api/teacher/students", headers=headers)
    assert all_res.status_code == 200
    assert all_res.json()["summary"] == {"total": 2, "active": 1, "inactive": 0, "risk": 1}

    risk_res = client.get("/api/teacher/students?status=risk", headers=headers)
    assert [s["username"] for s in risk_res.json()["students"]] == ["stu_risk"]

    # Trend + leaderboard
    trend_res = client.get("/api/teacher/weekly-trend", headers=headers)
    assert trend_res.status_code == 200
    assert len(trend_res.json()["labels"]) == 7
    assert trend_res.json()["data"][-1] >= 1

    lb_res = client.get("/api/teacher/leaderboard", headers=headers)
    assert lb_res.status_code == 200
    assert lb_res.json()["leaderboard"][0]["username"] == "stu_active"

    # IDOR blocked for unassigned student
    assert (
        client.get(f"/api/teacher/students/{s_other.id}", headers=headers).status_code == 403
    )

    # Notes & Goals CRUD
    note_res = client.post(
        "/api/teacher/notes",
        json={"student_id": s_active.id, "note": "Cok iyi gidiyor."},
        headers=headers,
    )
    assert note_res.status_code == 201
    note_id = note_res.json()["note"]["id"]

    goal_res = client.post(
        "/api/teacher/goals",
        json={"student_id": s_active.id, "title": "Haftalik 30 kelime", "target_words": 30},
        headers=headers,
    )
    assert goal_res.status_code == 201
    goal_id = goal_res.json()["goal"]["id"]

    toggle_res = client.patch(f"/api/teacher/goals/{goal_id}/toggle", headers=headers)
    assert toggle_res.status_code == 200
    assert toggle_res.json()["goal"]["is_completed"] is True

    detail_res = client.get(f"/api/teacher/students/{s_active.id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["student"]["repetition_breakdown"]["mastered"] == 1
    assert len(detail["recent_words"]) == 1
    assert len(detail["notes"]) == 1
    assert len(detail["goals"]) == 1

    assert client.delete(f"/api/teacher/notes/{note_id}", headers=headers).status_code == 200
    assert client.delete(f"/api/teacher/goals/{goal_id}", headers=headers).status_code == 200
