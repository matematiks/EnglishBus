from __future__ import annotations

import json
import re

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Unit, User, Word


def test_rbac_blocks_unauthorized_roles(
    client: TestClient,
    create_user,
    auth_headers,
) -> None:
    student = create_user(username="stu_rbac", role="student")
    teacher = create_user(username="tch_rbac", role="teacher", teacher_code="TR101")

    assert client.get("/api/admin/stats").status_code == 401
    assert client.get("/api/teacher/students").status_code == 401
    assert client.get("/api/messages/inbox").status_code == 401

    assert client.get("/api/admin/stats", headers=auth_headers(student)).status_code == 403
    assert client.get("/api/teacher/students", headers=auth_headers(student)).status_code == 403
    assert client.get("/api/admin/stats", headers=auth_headers(teacher)).status_code == 403
    assert client.get("/api/teacher/students", headers=auth_headers(teacher)).status_code == 200


def test_teacher_approval_generates_code_and_links_student(
    client: TestClient,
    create_user,
    auth_headers,
    db_session: Session,
) -> None:
    admin = create_user(username="admin_app", role="admin")

    reg = client.post(
        "/api/auth/register",
        json={"username": "new_teacher", "password": "secret123", "role": "teacher"},
    )
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["requires_approval"] is True
    teacher_id = reg_data["user"]["id"]

    # Pending teacher cannot log in
    blocked = client.post(
        "/api/auth/login", json={"username": "new_teacher", "password": "secret123"}
    )
    assert blocked.status_code == 403

    # Admin approves teacher -> AB123 code generated
    approved = client.post(
        f"/api/admin/users/{teacher_id}/approve",
        headers=auth_headers(admin),
    )
    assert approved.status_code == 200
    teacher_code = approved.json()["user"]["teacher_code"]
    assert teacher_code is not None
    assert re.fullmatch(r"[A-Z]{2}\d{3}", teacher_code)

    # Teacher can now log in
    t_login = client.post(
        "/api/auth/login", json={"username": "new_teacher", "password": "secret123"}
    )
    assert t_login.status_code == 200

    # Student registers with teacher_code
    s_reg = client.post(
        "/api/auth/register",
        json={
            "username": "linked_student",
            "password": "secret123",
            "role": "student",
            "teacher_code": teacher_code,
        },
    )
    assert s_reg.status_code == 201
    assert s_reg.json()["assigned_teacher"] is True

    stu = db_session.scalar(select(User).where(User.username == "linked_student"))
    assert stu is not None
    assert stu.assigned_teacher_id == teacher_id


def test_require_student_approval_setting(
    client: TestClient,
    create_user,
    auth_headers,
) -> None:
    admin = create_user(username="admin_cfg", role="admin")

    res = client.put(
        "/api/admin/settings",
        json={"require_student_approval": True},
        headers=auth_headers(admin),
    )
    assert res.status_code == 200
    assert res.json()["settings"]["require_student_approval"] is True

    reg = client.post(
        "/api/auth/register",
        json={"username": "pending_stu", "password": "secret123", "role": "student"},
    )
    assert reg.status_code == 201
    assert reg.json()["requires_approval"] is True
    stu_id = reg.json()["user"]["id"]

    blocked = client.post(
        "/api/auth/login", json={"username": "pending_stu", "password": "secret123"}
    )
    assert blocked.status_code == 403

    app_res = client.post(
        f"/api/admin/users/{stu_id}/approve",
        headers=auth_headers(admin),
    )
    assert app_res.status_code == 200

    ok = client.post(
        "/api/auth/login", json={"username": "pending_stu", "password": "secret123"}
    )
    assert ok.status_code == 200


def test_maintenance_mode_blocks_non_admin_login(
    client: TestClient,
    create_user,
    auth_headers,
) -> None:
    admin = create_user(username="admin_maint", password="secret123", role="admin")
    create_user(username="stu_maint", password="secret123", role="student")

    upd = client.put(
        "/api/admin/settings",
        json={"maintenance_mode": True, "maintenance_message": "Planli bakim var."},
        headers=auth_headers(admin),
    )
    assert upd.status_code == 200

    stu_login = client.post(
        "/api/auth/login", json={"username": "stu_maint", "password": "secret123"}
    )
    assert stu_login.status_code == 503
    assert "Planli bakim var." in stu_login.json()["detail"]

    admin_login = client.post(
        "/api/auth/login", json={"username": "admin_maint", "password": "secret123"}
    )
    assert admin_login.status_code == 200


def test_admin_user_management_and_self_protection(
    client: TestClient,
    create_user,
    auth_headers,
) -> None:
    admin = create_user(username="admin_self", role="admin")
    other = create_user(username="user_target", password="oldpassword", role="student")

    assert (
        client.post(
            f"/api/admin/users/{admin.id}/reject", headers=auth_headers(admin)
        ).status_code
        == 400
    )
    assert (
        client.put(
            f"/api/admin/users/{admin.id}/role",
            json={"role": "student"},
            headers=auth_headers(admin),
        ).status_code
        == 400
    )
    assert (
        client.delete(
            f"/api/admin/users/{admin.id}", headers=auth_headers(admin)
        ).status_code
        == 400
    )

    # Role change to teacher generates code
    role_res = client.put(
        f"/api/admin/users/{other.id}/role",
        json={"role": "teacher"},
        headers=auth_headers(admin),
    )
    assert role_res.status_code == 200
    assert role_res.json()["user"]["teacher_code"] is not None

    # Password reset works
    pw_res = client.post(
        f"/api/admin/users/{other.id}/reset-password",
        json={"new_password": "newpassword123"},
        headers=auth_headers(admin),
    )
    assert pw_res.status_code == 200

    login_res = client.post(
        "/api/auth/login", json={"username": "user_target", "password": "newpassword123"}
    )
    assert login_res.status_code == 200


def test_course_unit_word_crud_bulk_and_cascade(
    client: TestClient,
    create_user,
    auth_headers,
    db_session: Session,
) -> None:
    admin = create_user(username="admin_crud", role="admin")
    headers = auth_headers(admin)

    c_res = client.post(
        "/api/admin/courses",
        json={"name": "B1 Travel", "level": "B1", "description": "Travel English"},
        headers=headers,
    )
    assert c_res.status_code == 201
    course_id = c_res.json()["course"]["id"]

    u_res = client.post(
        f"/api/admin/courses/{course_id}/units",
        json={"name": "Airport", "stop_label": "Heathrow"},
        headers=headers,
    )
    assert u_res.status_code == 201
    unit_id = u_res.json()["unit"]["id"]

    w_res = client.post(
        f"/api/admin/units/{unit_id}/words",
        json={"english": "ticket", "turkish": "bilet"},
        headers=headers,
    )
    assert w_res.status_code == 201

    bulk_res = client.post(
        f"/api/admin/units/{unit_id}/words/bulk",
        json={"lines_text": "apple - elma\npassport\tpasaport\ninvalid_line\nboarding - binis"},
        headers=headers,
    )
    assert bulk_res.status_code == 201
    assert bulk_res.json()["created_count"] == 3
    assert bulk_res.json()["skipped_count"] == 1

    words_list = client.get(f"/api/admin/units/{unit_id}/words", headers=headers)
    assert words_list.status_code == 200
    assert len(words_list.json()["words"]) == 4

    del_res = client.delete(f"/api/admin/courses/{course_id}", headers=headers)
    assert del_res.status_code == 200
    assert db_session.scalar(select(Unit).where(Unit.course_id == course_id)) is None
    assert db_session.scalar(select(Word).where(Word.course_id == course_id)) is None


def test_teacher_scoping_and_student_inbox(
    client: TestClient,
    create_user,
    auth_headers,
    db_session: Session,
) -> None:
    teacher = create_user(username="t_scope", role="teacher", teacher_code="AB123")
    my_student = create_user(username="my_stu", role="student")
    other_student = create_user(username="other_stu", role="student")

    my_student.assigned_teacher_id = teacher.id
    db_session.commit()

    # Teacher sees only my_student
    list_res = client.get("/api/teacher/students", headers=auth_headers(teacher))
    assert list_res.status_code == 200
    usernames = [s["username"] for s in list_res.json()["students"]]
    assert usernames == ["my_stu"]

    # Teacher blocked from messaging unassigned student
    forbidden = client.post(
        "/api/teacher/messages/send",
        json={"recipient_id": other_student.id, "subject": "Hi", "body": "Test"},
        headers=auth_headers(teacher),
    )
    assert forbidden.status_code == 403

    # Teacher sends to assigned student -> student reads & marks read
    sent = client.post(
        "/api/teacher/messages/send",
        json={"recipient_id": my_student.id, "subject": "Odev", "body": "10 kelime calis."},
        headers=auth_headers(teacher),
    )
    assert sent.status_code == 201

    inbox = client.get("/api/messages/inbox", headers=auth_headers(my_student))
    assert inbox.status_code == 200
    assert inbox.json()["unread_count"] == 1
    msg_id = inbox.json()["messages"][0]["id"]
    assert inbox.json()["messages"][0]["sender_username"] == "t_scope"

    read_res = client.post(
        f"/api/messages/{msg_id}/read", headers=auth_headers(my_student)
    )
    assert read_res.status_code == 200

    inbox_after = client.get("/api/messages/inbox", headers=auth_headers(my_student))
    assert inbox_after.json()["unread_count"] == 0


def test_safe_json_backup_excludes_password_hash(
    client: TestClient,
    create_user,
    auth_headers,
    seed_course,
) -> None:
    admin = create_user(username="admin_bkp", role="admin")
    seed_course()

    res = client.get("/api/admin/backup/download", headers=auth_headers(admin))
    assert res.status_code == 200
    assert "attachment" in res.headers.get("content-disposition", "")
    assert "password_hash" not in res.text

    parsed = json.loads(res.text)
    assert len(parsed["users"]) >= 1
    assert len(parsed["courses"]) >= 1
    assert "password_hash" not in parsed["users"][0]
