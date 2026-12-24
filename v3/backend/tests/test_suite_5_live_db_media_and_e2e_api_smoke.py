from __future__ import annotations

import sqlite3
from pathlib import Path

from app.models.entities import Sentence
from app.services.practice_service import extract_required_words


def test_live_sqlite_db_media_and_deps_courses_integrity():
    backend_dir = Path(__file__).resolve().parents[1]
    repo_root = backend_dir.parents[1]
    live_db = backend_dir / "englishbus_v3.db"
    assert live_db.exists()

    conn = sqlite3.connect(str(live_db))
    cur = conn.cursor()
    try:
        courses = cur.execute(
            "SELECT id, slug, is_published FROM courses ORDER BY order_number"
        ).fetchall()
        assert [(c[1], c[2]) for c in courses] == [
            ("deps-pre-a1", 1),
            ("deps-a1", 1),
            ("deps-a2", 1),
            ("tematik-pre-a1", 1),
        ]

        word_counts = dict(
            cur.execute(
                "SELECT c.slug, COUNT(*) FROM words w JOIN courses c ON c.id = w.course_id GROUP BY c.slug"
            ).fetchall()
        )
        assert word_counts == {
            "deps-pre-a1": 300,
            "deps-a1": 450,
            "deps-a2": 857,
            "tematik-pre-a1": 300,
        }

        sent_count = cur.execute("SELECT COUNT(*) FROM sentences WHERE course_id = 2").fetchone()[0]
        assert sent_count >= 5344

        # Tum /assets/ medya yollari diskte gercekten var olmali (0 kirik link)
        broken_media: list[tuple[str, int, str]] = []
        for wid, img, aen, atr in cur.execute(
            "SELECT id, image_url, audio_en_url, audio_tr_url FROM words"
        ).fetchall():
            for url in (img, aen, atr):
                if url and url.startswith("/assets/"):
                    disk_file = repo_root / "kurslar" / url[len("/assets/"):]
                    if not disk_file.is_file():
                        broken_media.append(("words", wid, url))

        for sid, img, aen, atr in cur.execute(
            "SELECT id, image_url, audio_en_url, audio_tr_url FROM sentences"
        ).fetchall():
            for url in (img, aen, atr):
                if url and url.startswith("/assets/"):
                    disk_file = repo_root / "kurslar" / url[len("/assets/"):]
                    if not disk_file.is_file():
                        broken_media.append(("sentences", sid, url))

        assert broken_media == []

        # Hicbir kelime veya cumle eski /assets/Pre_A1/media/ yoluna isaret etmemeli
        legacy_words = cur.execute(
            "SELECT COUNT(*) FROM words WHERE image_url LIKE '%/assets/Pre_A1/media/%' "
            "OR audio_en_url LIKE '%/assets/Pre_A1/media/%' "
            "OR audio_tr_url LIKE '%/assets/Pre_A1/media/%'"
        ).fetchone()[0]
        legacy_sentences = cur.execute(
            "SELECT COUNT(*) FROM sentences WHERE image_url LIKE '%/assets/Pre_A1/media/%' "
            "OR audio_en_url LIKE '%/assets/Pre_A1/media/%' "
            "OR audio_tr_url LIKE '%/assets/Pre_A1/media/%'"
        ).fetchone()[0]
        assert legacy_words == 0
        assert legacy_sentences == 0

        # Hicbir cumlede bos veya OOV required_words olmamali
        pre_a1_vocab = {
            r[0].strip().lower()
            for r in cur.execute("SELECT english FROM words WHERE course_id = 2").fetchall()
        }
        for sid, req in cur.execute(
            "SELECT id, required_words FROM sentences WHERE course_id = 2"
        ).fetchall():
            tokens = [t.strip().lower() for t in (req or "").split(",") if t.strip()]
            assert len(tokens) > 0, f"Bos required_words: sentence_id={sid}"
            assert all(t in pre_a1_vocab for t in tokens), f"OOV token: sentence_id={sid}"
    finally:
        conn.close()


def test_full_end_to_end_user_journey_over_http(
    client, db_session, create_user, auth_headers, seed_course
):
    teacher = create_user("e2e_teacher", role="teacher", teacher_code="E2E99")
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
        ("give", "vermek"),
        ("take", "almak"),
        ("do", "yapmak"),
    ]
    course, units, words = seed_course(
        name="E2E DEPS Pre-A1",
        slug="e2e-deps-pre-a1",
        words_per_unit=[word_pairs],
    )
    vocab = [w.english for w in words]

    sample_sentences = [
        ("I want water.", "Su istiyorum."),
        ("You want water.", "Sen su istiyorsun."),
        ("Hello, I want water.", "Merhaba, su istiyorum."),
        ("I want food.", "Yiyecek istiyorum."),
        ("You want food.", "Sen yiyecek istiyorsun."),
        ("I have water.", "Suyum var."),
        ("I have food.", "Yiyecegim var."),
        ("You have water.", "Senin suyun var."),
        ("Hi, you have food.", "Selam, yiyecegin var."),
        ("Yes, I have water.", "Evet, suyum var."),
        ("No, I have food.", "Hayir, yiyecegim var."),
        ("Do you want water?", "Su ister misin?"),
        ("Give me water.", "Bana su ver."),  # me yok, acilmamali
    ]
    for idx, (en, tr) in enumerate(sample_sentences, start=1):
        req = extract_required_words(en, vocab)
        if en == "Give me water.":
            req = ["give", "me", "water"]
        db_session.add(
            Sentence(
                course_id=course.id,
                unit_id=units[0].id,
                english=en,
                turkish=tr,
                key_word=req[-1],
                required_words=",".join(req),
                order_number=idx,
            )
        )
    db_session.commit()

    # 1. Kayit & Giris
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "e2e_student",
            "password": "pass1234",
            "role": "student",
            "teacher_code": "E2E99",
        },
    )
    assert reg.status_code == 201
    login = client.post("/api/auth/login", json={"username": "e2e_student", "password": "pass1234"})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 2. Ayar guncelle
    s_upd = client.patch(
        "/api/user/settings",
        json={"theme": "night", "audio_speed": 1.1, "active_course_id": course.id},
        headers=headers,
    )
    assert s_upd.status_code == 200
    assert s_upd.json()["theme"] == "night"

    # 3. 38 adim Fibonacci calisarak ilk kelimeleri rep>=5 seviyesine tasi
    for _ in range(38):
        st = client.post("/api/study/start", json={"course_id": course.id}, headers=headers)
        assert st.status_code == 200
        data = st.json()
        comp = client.post(
            "/api/study/complete",
            json={
                "course_id": course.id,
                "completed_word_ids": [i["word_id"] for i in data["items"]],
                "expected_step": data["current_step"],
            },
            headers=headers,
        )
        assert comp.status_code == 200

    # 4. Cumle pratiginde acik cumlelerin tamamini exclude_ids ile tekrarsiz gez
    p1 = client.get(f"/api/practice/sentences?course_id={course.id}&limit=8", headers=headers)
    assert p1.status_code == 200
    d1 = p1.json()
    assert d1["status"] == "success"
    unlocked_n = d1["unlocked_sentence_count"]
    assert unlocked_n >= 1

    seen_ids = [s["id"] for s in d1["sentences"]]
    while len(seen_ids) < unlocked_n:
        p_next = client.get(
            f"/api/practice/sentences?course_id={course.id}&limit=8&exclude_ids={','.join(map(str, seen_ids))}",
            headers=headers,
        )
        assert p_next.status_code == 200
        batch_ids = [s["id"] for s in p_next.json()["sentences"]]
        assert set(batch_ids).isdisjoint(set(seen_ids))
        seen_ids.extend(batch_ids)
    assert len(set(seen_ids)) == unlocked_n

    # 5. Ogretmen mesaji -> Ogrenci gelen kutusu -> Okundu isaretleme
    t_msg = client.post(
        "/api/teacher/messages/send",
        json={"subject": "Tebrikler", "body": "Cok iyi gidiyorsun!"},
        headers=auth_headers(teacher),
    )
    assert t_msg.status_code == 201
    inbox = client.get("/api/messages/inbox", headers=headers)
    assert inbox.status_code == 200
    assert inbox.json()["unread_count"] == 1
    msg_id = inbox.json()["messages"][0]["id"]
    assert client.post(f"/api/messages/{msg_id}/read", headers=headers).status_code == 200

    # 6. Sifre onayli kurs sifirlama
    rst = client.post(
        "/api/study/reset",
        json={"course_id": course.id, "password": "pass1234"},
        headers=headers,
    )
    assert rst.status_code == 200
    stats_after = client.get(f"/api/courses/{course.id}/stats", headers=headers)
    assert stats_after.json()["total_seen"] == 0
