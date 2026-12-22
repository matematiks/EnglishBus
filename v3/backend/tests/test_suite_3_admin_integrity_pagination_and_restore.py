from __future__ import annotations

import json

from app.models.entities import Sentence, Unit, UserWordProgress


def test_admin_users_mastered_count_uses_8_repetitions(
    client, db_session, create_user, auth_headers, seed_course
):
    admin = create_user("adm_m8", role="admin")
    student = create_user("stu_m8", role="student")
    _course, _units, words = seed_course(
        words_per_unit=[[("one", "bir"), ("two", "iki"), ("three", "uc")]]
    )
    # 1 kelime rep=7 (Gelisen), 1 kelime rep=8 (Kalici)
    db_session.add_all(
        [
            UserWordProgress(user_id=student.id, word_id=words[0].id, repetition_count=7, next_review_step=20),
            UserWordProgress(user_id=student.id, word_id=words[1].id, repetition_count=8, next_review_step=30),
        ]
    )
    db_session.commit()

    res = client.get("/api/admin/users?search=stu_m8", headers=auth_headers(admin))
    assert res.status_code == 200
    row = res.json()["users"][0]
    assert row["words_learned"] == 2
    assert row["mastered_words"] == 1


def test_admin_sentences_pagination_and_update_validation(
    client, db_session, create_user, auth_headers, seed_course
):
    admin = create_user("adm_pag", role="admin")
    headers = auth_headers(admin)
    c1, u1, _ = seed_course(
        name="Course One",
        slug="course-one",
        words_per_unit=[[("I", "ben"), ("want", "istemek"), ("water", "su"), ("tea", "cay")]],
    )
    c2, u2, _ = seed_course(name="Course Two", slug="course-two", words_per_unit=[[("book", "kitap")]])

    for i in range(12):
        db_session.add(
            Sentence(
                course_id=c1.id,
                unit_id=u1[0].id,
                english=f"I want water {i}.",
                turkish=f"Su istiyorum {i}.",
                key_word="water",
                required_words="i,want,water",
                order_number=i + 1,
            )
        )
    db_session.commit()

    page1 = client.get(f"/api/admin/courses/{c1.id}/sentences?limit=5&offset=0", headers=headers)
    assert page1.status_code == 200
    assert page1.json()["total_count"] == 12
    assert len(page1.json()["sentences"]) == 5

    page2 = client.get(f"/api/admin/courses/{c1.id}/sentences?limit=5&offset=5", headers=headers)
    assert page2.status_code == 200
    assert page2.json()["total_count"] == 12
    assert len(page2.json()["sentences"]) == 5
    assert {s["id"] for s in page1.json()["sentences"]}.isdisjoint(
        {s["id"] for s in page2.json()["sentences"]}
    )

    target_id = page1.json()["sentences"][0]["id"]
    # Farkli kursa ait unit_id reddedilmeli
    bad_unit = client.put(
        f"/api/admin/sentences/{target_id}",
        json={"unit_id": u2[0].id},
        headers=headers,
    )
    assert bad_unit.status_code == 400

    # required_words="" gonderildiginde otomatik cikarma calismali
    auto_req = client.put(
        f"/api/admin/sentences/{target_id}",
        json={"english": "I want tea.", "turkish": "Cay istiyorum.", "required_words": ""},
        headers=headers,
    )
    assert auto_req.status_code == 200
    assert auto_req.json()["sentence"]["required_words"] == "i,want,tea"


def test_admin_backup_preview_merge_restore_order_collision_and_db_viewer(
    client, db_session, create_user, auth_headers, seed_course
):
    admin = create_user("adm_bkp", role="admin")
    headers = auth_headers(admin)
    course, units, words = seed_course(name="Merge Course", slug="merge-course")
    db_session.add(
        Sentence(
            course_id=course.id,
            unit_id=units[0].id,
            english="I am here.",
            turkish="Buradayim.",
            key_word="here",
            required_words="i,am,here",
            order_number=1,
        )
    )
    db_session.commit()

    # Sunucuda yedek olustur ve onizlemede sentences_count kontrol et
    c_res = client.post("/api/admin/backup/create", headers=headers)
    assert c_res.status_code == 201
    bkp_id = c_res.json()["backup"]["id"]

    prev = client.get(f"/api/admin/backup/{bkp_id}/preview", headers=headers)
    assert prev.status_code == 200
    assert prev.json()["sentences_count"] == 1

    # Ayni course icinde ayni order_number=1 ama farkli isimle bir unite olan yedegi merge restore et (500 vermemeli)
    upload_payload = {
        "backup_data": {
            "courses": [
                {
                    "id": 999,
                    "name": "Merge Course",
                    "slug": "merge-course",
                    "level": "A1",
                    "description": "",
                    "order_number": 1,
                    "lock_units": False,
                    "is_published": True,
                }
            ],
            "units": [
                {
                    "id": 888,
                    "course_id": 999,
                    "name": "Extra Imported Stop",
                    "stop_label": "Stop X",
                    "order_number": 1,
                }
            ],
            "words": [],
            "sentences": [],
        },
        "mode": "merge",
    }
    up_res = client.post("/api/admin/backup/restore-upload", json=upload_payload, headers=headers)
    assert up_res.status_code == 200
    assert up_res.json()["summary"]["added_units"] == 1

    created_unit = db_session.query(Unit).filter(Unit.name == "Extra Imported Stop").one()
    assert created_unit.order_number == 2

    # 14 tablo icinde translation_cache bulunmali ve password_hash gizli kalmali
    tables_res = client.get("/api/admin/db/tables", headers=headers)
    assert tables_res.status_code == 200
    names = {t["name"] for t in tables_res.json()["tables"]}
    assert "translation_cache" in names
    assert len(names) == 14

    users_tbl = client.get("/api/admin/db/tables/users", headers=headers)
    assert users_tbl.status_code == 200
    assert "password_hash" not in users_tbl.json()["columns"]

    # Temizlik: olusturulan disk yedegini sil
    del_res = client.delete(f"/api/admin/backup/{bkp_id}", headers=headers)
    assert del_res.status_code == 200
    assert words[0].id > 0
