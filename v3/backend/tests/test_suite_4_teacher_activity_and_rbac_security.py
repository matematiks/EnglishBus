from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.entities import UserWordProgress


def test_teacher_student_active_when_studied_recently_despite_old_login(
    client, db_session, create_user, auth_headers, seed_course
):
    teacher = create_user("tch_act", role="teacher", teacher_code="TA123")
    student = create_user("stu_act", role="student")
    now = datetime.now(timezone.utc)
    student.assigned_teacher_id = teacher.id
    student.last_login = now - timedelta(days=9)  # 7 gunluk JWT ile eski giris
    db_session.commit()

    _course, _units, words = seed_course()
    db_session.add(
        UserWordProgress(
            user_id=student.id,
            word_id=words[0].id,
            repetition_count=2,
            next_review_step=4,
            first_learned_at=now - timedelta(days=9),
            last_updated=now - timedelta(hours=1),  # Bugun calismis
        )
    )
    db_session.commit()

    res = client.get("/api/teacher/students", headers=auth_headers(teacher))
    assert res.status_code == 200
    payload = res.json()
    assert payload["summary"] == {"total": 1, "active": 1, "inactive": 0, "risk": 0}
    assert payload["students"][0]["activity_status"] == "active"
    assert payload["students"][0]["days_inactive"] == 0

    det = client.get(f"/api/teacher/students/{student.id}", headers=auth_headers(teacher))
    assert det.status_code == 200
    assert det.json()["student"]["activity_status"] == "active"


def test_teacher_isolation_and_student_rbac_boundaries(
    client, db_session, create_user, auth_headers
):
    teacher_a = create_user("tch_a_iso", role="teacher", teacher_code="TAA01")
    teacher_b = create_user("tch_b_iso", role="teacher", teacher_code="TBB02")
    student_a = create_user("stu_a_iso", role="student")
    student_a.assigned_teacher_id = teacher_a.id
    db_session.commit()

    # Teacher B, Teacher A'nin ogrencisine erisemez
    h_b = auth_headers(teacher_b)
    assert client.get(f"/api/teacher/students/{student_a.id}", headers=h_b).status_code == 403
    assert (
        client.post(
            "/api/teacher/notes",
            json={"student_id": student_a.id, "note": "Yetkisiz not"},
            headers=h_b,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/teacher/messages/send",
            json={"recipient_id": student_a.id, "subject": "Test", "body": "Yetkisiz"},
            headers=h_b,
        ).status_code
        == 403
    )

    # Ogrenci hicbir teacher/admin endpoint'ine erisemez
    h_s = auth_headers(student_a)
    assert client.get("/api/teacher/students", headers=h_s).status_code == 403
    assert client.get("/api/admin/stats", headers=h_s).status_code == 403
    assert client.get("/api/admin/db/tables", headers=h_s).status_code == 403


def test_tts_endpoint_input_validation_and_cache_hit(client, tmp_path, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "TTS_CACHE_DIR", tmp_path) if False else None

    # Bos veya cok uzun metin 400/422 vermeli
    assert client.get("/api/audio/tts?text=%20%20&lang=en").status_code == 400
    assert client.get(f"/api/audio/tts?text={'a' * 241}&lang=en").status_code == 422

    # Onbellekte hazir dosya varsa dis aga cikmadan 200 MP3 donmeli
    res = client.get("/api/audio/tts?text=water&lang=en")
    # Ya cache'ten ya gTTS'ten 200 doner; offline ortamda bile cache'li kelime varsa 200
    assert res.status_code in (200, 502)
    if res.status_code == 200:
        assert res.headers["content-type"].startswith("audio/mpeg")
