from __future__ import annotations

import io
import sys
import types
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import config as config_mod
from app.core.database import Base, get_db
from app.core.security import get_current_user
from app.main import app
from app.models.entities import (
    Course,
    Sentence,
    Unit,
    User,
    UserCourseProgress,
    UserSentenceProgress,
    UserWordProgress,
    Word,
)
from app.services import practice_service
from app.services.srs_engine import complete_session, fibonacci, reset_course_progress, start_session


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_user_course(db):
    user = User(
        username="tester",
        password_hash="hashed",
        role="student",
        approval_status="approved",
    )
    course = Course(
        name="Test Course",
        slug="test-course",
        level="Pre-A1",
        order_number=1,
        lock_units=False,
        is_published=True,
    )
    db.add_all([user, course])
    db.flush()
    unit = Unit(course_id=course.id, name="Unit 1", stop_label="Stop 01", order_number=1)
    db.add(unit)
    db.flush()
    words = []
    for idx, en in enumerate(["hello", "water", "apple", "book", "park"], start=1):
        w = Word(
            course_id=course.id,
            unit_id=unit.id,
            english=en,
            turkish=f"tr_{en}",
            order_number=idx,
            image_url=f"/assets/media/images/{en}.webp",
            audio_en_url=f"/assets/media/audio_en/{en}.mp3",
            audio_tr_url=f"/assets/media/audio_tr/{en}.mp3",
        )
        words.append(w)
    db.add_all(words)
    db.commit()
    return user, course, unit, words


def test_fibonacci_sequence_canonical():
    assert [fibonacci(n) for n in range(1, 7)] == [1, 1, 2, 3, 5, 8]


def test_srs_idempotency_and_avalanche_guard(db_session):
    user, course, _unit, words = _seed_user_course(db_session)
    w1, w2 = words[0], words[1]

    # Step 1: start returns first NEW word
    s1 = start_session(db_session, user.id, course.id)
    assert s1["current_step"] == 1
    assert [item["word_id"] for item in s1["items"]] == [w1.id]

    # Complete w1 at step 1 -> advances to step 2
    c1 = complete_session(db_session, user.id, course.id, [w1.id], expected_step=1)
    assert c1["already_completed"] is False
    assert c1["new_step"] == 2

    # Re-submitting with stale expected_step=1 is idempotent
    c1_dup = complete_session(db_session, user.id, course.id, [w1.id], expected_step=1)
    assert c1_dup["already_completed"] is True
    assert c1_dup["words_updated"] == 0
    assert c1_dup["new_step"] == 2

    # Avalanche Guard: force both w1 and w2 to be overdue at step 2
    now = datetime.now(timezone.utc)
    wp1 = db_session.get(UserWordProgress, (user.id, w1.id))
    wp1.next_review_step = 2
    db_session.add(
        UserWordProgress(
            user_id=user.id,
            word_id=w2.id,
            repetition_count=1,
            next_review_step=2,
            first_learned_at=now,
            last_updated=now,
        )
    )
    db_session.commit()

    # Completing only w1 leaves w2 overdue -> current_step MUST stay at 2
    partial = complete_session(db_session, user.id, course.id, [w1.id], expected_step=2)
    assert partial["new_step"] == 2

    # Completing remaining overdue w2 allows step to advance to 3
    full = complete_session(db_session, user.id, course.id, [w2.id], expected_step=2)
    assert full["new_step"] == 3


def test_practice_zero_leakage_and_fresh_word_priority(db_session):
    user, course, unit, words = _seed_user_course(db_session)
    now = datetime.now(timezone.utc)
    db_session.add(UserCourseProgress(user_id=user.id, course_id=course.id, current_step=20))

    # w0: rep=7 (older mastered), w1: rep=5 (freshly promoted), w2: rep=4 (NOT unlocked!)
    db_session.add_all(
        [
            UserWordProgress(
                user_id=user.id,
                word_id=words[0].id,
                repetition_count=7,
                next_review_step=25,
                first_learned_at=now - timedelta(days=5),
                last_updated=now - timedelta(days=1),
            ),
            UserWordProgress(
                user_id=user.id,
                word_id=words[1].id,
                repetition_count=5,
                next_review_step=21,
                first_learned_at=now - timedelta(days=2),
                last_updated=now,
            ),
            UserWordProgress(
                user_id=user.id,
                word_id=words[2].id,
                repetition_count=4,
                next_review_step=20,
                first_learned_at=now - timedelta(days=1),
                last_updated=now,
            ),
        ]
    )

    # Create 10 sentences requiring only w0 (old), 1 requiring w0+w1 (fresh), 1 requiring w2 (locked)
    sents = [
        Sentence(
            course_id=course.id,
            unit_id=unit.id,
            english=f"Hello number {i}.",
            turkish=f"Merhaba {i}.",
            key_word="hello",
            required_words="hello",
            order_number=i,
        )
        for i in range(1, 11)
    ]
    fresh_sent = Sentence(
        course_id=course.id,
        unit_id=unit.id,
        english="Hello water.",
        turkish="Merhaba su.",
        key_word="water",
        required_words="hello,water",
        order_number=11,
    )
    locked_sent = Sentence(
        course_id=course.id,
        unit_id=unit.id,
        english="Hello apple.",
        turkish="Merhaba elma.",
        key_word="apple",
        required_words="hello,apple",
        order_number=12,
    )
    db_session.add_all([*sents, fresh_sent, locked_sent])
    db_session.commit()

    res = practice_service.generate_practice_sentences(
        db_session, user.id, course.id, limit=4
    )
    assert res["status"] == "success"
    assert res["unlocked_sentence_count"] == 11
    assert res["total_sentence_count"] == 12

    returned_ens = {s["english"] for s in res["sentences"]}
    assert "Hello apple." not in returned_ens  # zero leakage
    assert "Hello water." in returned_ens  # fresh rep=5 guaranteed


def test_practice_post_endpoint_supports_over_250_exclude_ids(db_session):
    user, course, unit, words = _seed_user_course(db_session)
    now = datetime.now(timezone.utc)
    db_session.add(UserCourseProgress(user_id=user.id, course_id=course.id, current_step=20))
    db_session.add(
        UserWordProgress(
            user_id=user.id,
            word_id=words[0].id,
            repetition_count=6,
            next_review_step=22,
            first_learned_at=now,
            last_updated=now,
        )
    )
    sents = [
        Sentence(
            course_id=course.id,
            unit_id=unit.id,
            english=f"Hello sentence {i}.",
            turkish=f"Merhaba cumle {i}.",
            key_word="hello",
            required_words="hello",
            order_number=i,
        )
        for i in range(1, 266)
    ]
    db_session.add_all(sents)
    db_session.commit()

    all_ids = [s.id for s in sents]
    exclude_260 = all_ids[:260]
    expected_remaining = set(all_ids[260:])

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/practice/sentences",
            json={"course_id": course.id, "limit": 8, "exclude_ids": exclude_260},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["unlocked_sentence_count"] == 265
        got_ids = {s["id"] for s in data["sentences"]}
        assert got_ids == expected_remaining

        # Wrap-around gracefully when ALL unlocked IDs are excluded
        wrap_resp = client.post(
            "/api/practice/sentences",
            json={"course_id": course.id, "limit": 5, "exclude_ids": all_ids},
        )
        assert wrap_resp.status_code == 200
        assert len(wrap_resp.json()["sentences"]) == 5
    finally:
        app.dependency_overrides.clear()


def test_version_asset_url_behavior(tmp_path, monkeypatch):
    asset_file = tmp_path / "media" / "images" / "hello.webp"
    asset_file.parent.mkdir(parents=True)
    asset_file.write_bytes(b"0" * 1234)

    patched_with_el = replace(
        config_mod.settings,
        LEGACY_ASSETS_DIR=tmp_path,
        ELEVENLABS_API_KEY="test-key",
        ELEVENLABS_MODEL_ID="eleven_turbo_v2_5",
    )
    monkeypatch.setattr(config_mod, "settings", patched_with_el)

    img_url = config_mod.version_asset_url("/assets/media/images/hello.webp")
    assert img_url is not None and img_url.startswith("/assets/media/images/hello.webp?v=")
    assert img_url.endswith("-1234")

    tts_el = config_mod.version_asset_url("/api/audio/tts?lang=en&text=hello")
    assert tts_el == "/api/audio/tts?lang=en&text=hello&v=el-eleven_turbo_v2_5"

    patched_no_el = replace(patched_with_el, ELEVENLABS_API_KEY="")
    monkeypatch.setattr(config_mod, "settings", patched_no_el)
    tts_edge = config_mod.version_asset_url("/api/audio/tts?lang=en&text=hello")
    assert tts_edge == "/api/audio/tts?lang=en&text=hello&v=edge"


def test_tts_fallback_chain_elevenlabs_to_edge_to_gtts(tmp_path, monkeypatch):
    patched = replace(
        practice_service.settings,
        ELEVENLABS_API_KEY="test-key",
        ELEVENLABS_MODEL_ID="eleven_turbo_v2_5",
        TTS_CACHE_DIR=tmp_path,
    )
    monkeypatch.setattr(practice_service, "settings", patched)
    practice_service._provider_blocked_until["elevenlabs"] = 0.0
    practice_service._provider_blocked_until["edge"] = 0.0

    valid_mp3_edge = b"ID3" + b"\x00" * 1000
    valid_mp3_gtts = b"ID3" + b"\x01" * 1000
    calls = {"el": 0, "edge": 0, "gtts": 0}

    # 1. ElevenLabs fails -> enters cooldown & falls back to edge-tts and caches atomically
    def fail_el(_text, _lang):
        calls["el"] += 1
        raise RuntimeError("ElevenLabs down")

    def ok_edge(_t, voice, rate):
        calls["edge"] += 1
        return valid_mp3_edge

    monkeypatch.setattr(practice_service, "_synthesize_elevenlabs_bytes", fail_el)
    monkeypatch.setattr(practice_service, "_synthesize_edge_tts_bytes", ok_edge)

    out1 = practice_service.get_or_create_tts_audio("Good day", "en", cache_dir=tmp_path)
    assert out1 == valid_mp3_edge
    assert len(list(tmp_path.glob("en_edge_*.mp3"))) == 1
    assert calls["el"] == 1 and calls["edge"] == 1

    # 2. ElevenLabs skipped via cooldown; edge-tts fails -> enters cooldown & falls back to gTTS
    def fail_edge(_t, voice, rate):
        calls["edge"] += 1
        raise RuntimeError("edge down")

    monkeypatch.setattr(practice_service, "_synthesize_edge_tts_bytes", fail_edge)

    fake_gtts_mod = types.ModuleType("gtts")

    class FakeGTTS:
        def __init__(self, text, lang, tld):
            calls["gtts"] += 1
            self.text = text

        def write_to_fp(self, fp: io.BytesIO):
            fp.write(valid_mp3_gtts)

    fake_gtts_mod.gTTS = FakeGTTS
    monkeypatch.setitem(sys.modules, "gtts", fake_gtts_mod)

    out2 = practice_service.get_or_create_tts_audio("Backup test", "tr", cache_dir=tmp_path)
    assert out2 == valid_mp3_gtts
    assert len(list(tmp_path.glob("tr_edge_*.mp3"))) == 1
    assert calls["el"] == 1 and calls["edge"] == 2 and calls["gtts"] == 1

    # 3. Subsequent uncached call skips both failing providers via cooldown and hits gTTS directly
    out3 = practice_service.get_or_create_tts_audio("Second backup", "tr", cache_dir=tmp_path)
    assert out3 == valid_mp3_gtts
    assert calls["el"] == 1 and calls["edge"] == 2 and calls["gtts"] == 2

    # Clean up cooldown state for any later tests
    practice_service._provider_blocked_until["elevenlabs"] = 0.0
    practice_service._provider_blocked_until["edge"] = 0.0


def _seed_sentence_srs_course(db, sentence_count: int = 15):
    user, course, unit, words = _seed_user_course(db)
    now = datetime.now(timezone.utc)
    db.add(UserCourseProgress(user_id=user.id, course_id=course.id, current_step=20))
    db.add(
        UserWordProgress(
            user_id=user.id,
            word_id=words[0].id,
            repetition_count=6,
            next_review_step=22,
            first_learned_at=now,
            last_updated=now,
        )
    )
    sents = [
        Sentence(
            course_id=course.id,
            unit_id=unit.id,
            english=f"Hello srs {i}.",
            turkish=f"Merhaba srs {i}.",
            key_word="hello",
            required_words="hello",
            order_number=i,
        )
        for i in range(1, sentence_count + 1)
    ]
    db.add_all(sents)
    db.commit()
    return user, course, unit, sents


def test_sentence_fibonacci_gaps_and_mastered_cap(db_session):
    user, course, _unit, sents = _seed_sentence_srs_course(db_session, sentence_count=5)
    s1 = sents[0]

    # Rep 1 -> gap +8 (Fib(1)=1 * 8)
    r1 = practice_service.complete_practice_sentences(db_session, user.id, course.id, [s1.id])
    assert r1 == {"status": "success", "updated_count": 1, "sentence_step": 1, "mastered_count": 0}
    row = db_session.get(UserSentenceProgress, (user.id, s1.id))
    assert row.seen_count == 1
    assert row.next_review_step == 1 + 8

    # Rep 2 -> gap +8 (Fib(2)=1 * 8)
    r2 = practice_service.complete_practice_sentences(db_session, user.id, course.id, [s1.id])
    assert r2["sentence_step"] == 2 and r2["mastered_count"] == 0
    row = db_session.get(UserSentenceProgress, (user.id, s1.id))
    assert row.seen_count == 2
    assert row.next_review_step == 2 + 8

    # Rep 3 -> gap +16 (Fib(3)=2 * 8)
    r3 = practice_service.complete_practice_sentences(db_session, user.id, course.id, [s1.id])
    assert r3["sentence_step"] == 3 and r3["mastered_count"] == 0
    row = db_session.get(UserSentenceProgress, (user.id, s1.id))
    assert row.seen_count == 3
    assert row.next_review_step == 3 + 16

    # Rep 4 -> MASTERED (retired from due queue with huge offset)
    r4 = practice_service.complete_practice_sentences(db_session, user.id, course.id, [s1.id])
    assert r4["sentence_step"] == 4 and r4["mastered_count"] == 1
    row = db_session.get(UserSentenceProgress, (user.id, s1.id))
    assert row.seen_count == 4
    assert row.next_review_step >= 1_000_000


def test_sentence_balanced_batch_caps_due_reviews_and_hides_mastered(db_session):
    user, course, _unit, sents = _seed_sentence_srs_course(db_session, sentence_count=15)
    now = datetime.now(timezone.utc)

    # 5 sentences due for review (seen_count=1, next_review_step=0),
    # 2 sentences mastered (seen_count=4),
    # 8 sentences unseen (seen_count=0).
    for s in sents[:5]:
        db_session.add(
            UserSentenceProgress(
                user_id=user.id,
                sentence_id=s.id,
                course_id=course.id,
                seen_count=1,
                next_review_step=0,
                last_seen_at=now - timedelta(hours=2),
            )
        )
    for s in sents[5:7]:
        db_session.add(
            UserSentenceProgress(
                user_id=user.id,
                sentence_id=s.id,
                course_id=course.id,
                seen_count=4,
                next_review_step=1_000_000,
                last_seen_at=now - timedelta(hours=5),
            )
        )
    db_session.commit()

    res = practice_service.generate_practice_sentences(db_session, user.id, course.id, limit=8)
    assert res["unlocked_sentence_count"] == 15
    assert res["seen_sentence_count"] == 7
    assert res["mastered_sentence_count"] == 2
    assert res["due_sentence_count"] == 5

    types = [c["card_type"] for c in res["sentences"]]
    assert types.count("REVIEW") == 3
    assert types.count("NEW") == 5
    assert types.count("MASTERED") == 0


def test_practice_complete_endpoint_and_course_reset_clears_sentences(db_session):
    user, course, _unit, sents = _seed_sentence_srs_course(db_session, sentence_count=6)
    target_ids = [sents[0].id, sents[1].id]

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/practice/sentences/complete",
            json={"course_id": course.id, "completed_sentence_ids": target_ids},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "success"
        assert body["updated_count"] == 2
        assert body["sentence_step"] == 2
    finally:
        app.dependency_overrides.clear()

    assert (
        db_session.query(UserSentenceProgress)
        .filter_by(user_id=user.id, course_id=course.id)
        .count()
        == 2
    )

    reset_course_progress(db_session, user.id, course.id)
    assert (
        db_session.query(UserSentenceProgress)
        .filter_by(user_id=user.id, course_id=course.id)
        .count()
        == 0
    )


def test_sentence_audio_speed_setting_persists_and_validates(db_session):
    user, _course, _unit, _words = _seed_user_course(db_session)

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        client = TestClient(app)
        g0 = client.get("/api/user/settings")
        assert g0.status_code == 200
        assert g0.json()["audio_speed"] == 1.0
        assert g0.json()["sentence_audio_speed"] == 1.0

        p1 = client.patch(
            "/api/user/settings",
            json={"audio_speed": 1.1, "sentence_audio_speed": 0.85},
        )
        assert p1.status_code == 200
        assert p1.json()["audio_speed"] == 1.1
        assert p1.json()["sentence_audio_speed"] == 0.85

        g1 = client.get("/api/user/settings")
        assert g1.status_code == 200
        assert g1.json()["sentence_audio_speed"] == 0.85

        # Out-of-range rejected by schema validation
        p_bad = client.patch("/api/user/settings", json={"sentence_audio_speed": 2.0})
        assert p_bad.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_open_thematic_course_unlocked_without_breaking_sequential_track(db_session):
    from fastapi import HTTPException
    from app.services.unit_service import ensure_course_unlocked, get_courses_with_lock_status

    user = User(
        username="thematic_student",
        password_hash="hashed",
        role="student",
        approval_status="approved",
    )
    c1 = Course(name="DEPS Pre-A1", slug="t-deps-1", level="Pre-A1", order_number=1, lock_units=True, is_published=True)
    c2 = Course(name="DEPS A1", slug="t-deps-2", level="A1", order_number=2, lock_units=True, is_published=True)
    c_free = Course(name="Tematik Pre-A1", slug="t-thematic", level="Pre-A1", order_number=3, lock_units=False, is_published=True)
    db_session.add_all([user, c1, c2, c_free])
    db_session.flush()

    for c, w_en in ((c1, "hello"), (c2, "street"), (c_free, "apple")):
        u = Unit(course_id=c.id, name="U1", stop_label="Stop 01", order_number=1)
        db_session.add(u)
        db_session.flush()
        db_session.add(Word(course_id=c.id, unit_id=u.id, english=w_en, turkish="tr", order_number=1))
    db_session.commit()

    listed = {item["slug"]: item for item in get_courses_with_lock_status(db_session, user)}
    assert listed["t-deps-1"]["is_locked"] is False
    assert listed["t-deps-2"]["is_locked"] is True
    assert listed["t-thematic"]["is_locked"] is False

    # Direct access check: free thematic course allowed, sequential c2 blocked
    ensure_course_unlocked(db_session, user.id, c_free.id)
    with pytest.raises(HTTPException) as exc_info:
        ensure_course_unlocked(db_session, user.id, c2.id)
    assert exc_info.value.status_code == 403
