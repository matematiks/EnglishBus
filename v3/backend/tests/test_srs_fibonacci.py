from __future__ import annotations

from unittest.mock import patch

import pytest

from app.models.entities import UserCourseProgress, UserWordProgress
from app.services.srs_engine import (
    complete_session,
    fibonacci,
    reset_course_progress,
    start_session,
)


def test_fibonacci_canonical_sequence():
    expected = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
    assert [fibonacci(i) for i in range(1, 11)] == expected
    assert fibonacci(0) == 0


def test_canonical_9_step_12_card_pattern(db_session, create_user, seed_course):
    """
    Kanonik 9 adim / 12 kart deseni:
    ["I", "I", "I", "am", "am", "I", "am", "here", "here", "am", "I", "here"]
    """
    user = create_user("pattern_user")
    course, _units, _words = seed_course(
        words_per_unit=[[("I", "ben"), ("am", "olmak"), ("here", "burada")]]
    )

    shown_sequence: list[str] = []
    for _ in range(9):
        session = start_session(db_session, user.id, course.id)
        items = session["items"]
        assert len(items) > 0
        shown_sequence.extend(card["english"] for card in items)
        complete_session(
            db_session,
            user.id,
            course.id,
            [card["word_id"] for card in items],
            expected_step=session["current_step"],
        )

    assert shown_sequence == [
        "I", "I", "I", "am", "am", "I", "am", "here", "here", "am", "I", "here"
    ]


def test_infinite_repetition_across_units(db_session, create_user, seed_course):
    """Unit 1 kelimesi ogrenildikten sonra Unit 2'ye gecilse bile surekli modda tekrar gelir."""
    user = create_user("multi_unit_user")
    course, units, words = seed_course(
        words_per_unit=[
            [("sun", "gunes")],
            [("moon", "ay")],
        ],
        lock_units=False,
    )

    # Adim 1 -> Unit 1'den 'sun'
    s1 = start_session(db_session, user.id, course.id)
    assert [c["english"] for c in s1["items"]] == ["sun"]
    complete_session(db_session, user.id, course.id, [words[0].id], expected_step=1)

    # Manuel Unit 2 calissak bile ('moon')
    s2 = start_session(db_session, user.id, course.id, unit_id=units[1].id)
    assert "moon" in [c["english"] for c in s2["items"]]
    complete_session(db_session, user.id, course.id, [words[1].id], expected_step=s2["current_step"], unit_id=units[1].id)

    # Surekli moda donunce Unit 1'deki 'sun' kelimesi de tekrar olarak gelmeye devam eder
    seen_words_later: set[str] = set()
    for _ in range(5):
        s = start_session(db_session, user.id, course.id)
        seen_words_later.update(c["english"] for c in s["items"])
        complete_session(
            db_session,
            user.id,
            course.id,
            [c["word_id"] for c in s["items"]],
            expected_step=s["current_step"],
        )

    assert "sun" in seen_words_later
    assert "moon" in seen_words_later


def test_infinite_repetition_over_200_step_gap_jump(db_session, create_user, seed_course):
    """
    Tek kelimeyle 15+ tekrar yapilip Fibonacci araligi 377+ adima ciktiginda bile
    200-step sinirina takilmadan O(1) sicrama ile karti getirir.
    """
    user = create_user("deep_fib_user")
    course, _units, words = seed_course(words_per_unit=[[("bridge", "kopru")]])

    last_step = 0
    for idx in range(16):
        session = start_session(db_session, user.id, course.id)
        assert len(session["items"]) == 1
        assert session["items"][0]["word_id"] == words[0].id
        assert session["current_step"] > last_step
        last_step = session["current_step"]
        complete_session(
            db_session,
            user.id,
            course.id,
            [words[0].id],
            expected_step=session["current_step"],
        )

    uwp = db_session.get(UserWordProgress, (user.id, words[0].id))
    assert uwp is not None
    assert uwp.repetition_count == 16
    assert last_step > 500  # 200 adim bariyerini sorunsuz asti


def test_complete_session_idempotency(db_session, create_user, seed_course):
    """Ayni expected_step ile ikinci kez complete_session cagrildiginda veri degismez."""
    user = create_user("idem_user")
    course, _units, words = seed_course(words_per_unit=[[("book", "kitap"), ("pen", "kalem")]])

    s1 = start_session(db_session, user.id, course.id)
    res1 = complete_session(db_session, user.id, course.id, [words[0].id], expected_step=1)
    assert res1["already_completed"] is False
    assert res1["new_step"] == 2
    assert res1["words_updated"] == 1

    # Cift tiklama: eski step=1 tekrar gonderiliyor
    res2 = complete_session(db_session, user.id, course.id, [words[0].id], expected_step=1)
    assert res2["already_completed"] is True
    assert res2["new_step"] == 2
    assert res2["words_updated"] == 0

    uwp = db_session.get(UserWordProgress, (user.id, words[0].id))
    assert uwp.repetition_count == 1


def test_atomic_rollback_on_error(db_session, create_user, seed_course):
    """complete_session icinde hata cikarsa ne kelime ilerlemesi ne current_step degisir."""
    user = create_user("rollback_user")
    course, _units, words = seed_course(words_per_unit=[[("apple", "elma")]], lock_units=True)

    start_session(db_session, user.id, course.id)

    with patch("app.services.srs_engine.try_unlock_next_unit", side_effect=RuntimeError("Simule DB hatasi")):
        with pytest.raises(RuntimeError, match="Simule DB hatasi"):
            complete_session(db_session, user.id, course.id, [words[0].id], expected_step=1)

    db_session.expire_all()
    assert db_session.get(UserWordProgress, (user.id, words[0].id)) is None
    prog = db_session.get(UserCourseProgress, (user.id, course.id))
    assert prog is not None
    assert prog.current_step == 1


def test_avalanche_guard_40_card_cap(db_session, create_user, seed_course):
    """55 gecikmis tekrar kartinda ilk 40 doner, adim artmaz; kalan 15 bitince adim artar."""
    user = create_user("avalanche_user")
    word_pairs = [(f"word{i}", f"kelime{i}") for i in range(1, 56)]
    course, _units, words = seed_course(words_per_unit=[word_pairs])

    db_session.add(UserCourseProgress(user_id=user.id, course_id=course.id, current_step=10, max_open_unit_order=1))
    for w in words:
        db_session.add(
            UserWordProgress(user_id=user.id, word_id=w.id, repetition_count=1, next_review_step=10)
        )
    db_session.commit()

    # Batch 1: 40 kart donmeli, has_more=True
    s1 = start_session(db_session, user.id, course.id, max_items=40)
    assert s1["total_count"] == 40
    assert s1["has_more"] is True
    assert s1["current_step"] == 10

    r1 = complete_session(
        db_session,
        user.id,
        course.id,
        [c["word_id"] for c in s1["items"]],
        expected_step=10,
    )
    assert r1["new_step"] == 10  # Kalan 15 kart oldugu icin adim artmamali

    # Batch 2: Kalan 15 kart donmeli, has_more=False
    s2 = start_session(db_session, user.id, course.id, max_items=40)
    assert s2["total_count"] == 15
    assert s2["has_more"] is False
    assert s2["current_step"] == 10

    r2 = complete_session(
        db_session,
        user.id,
        course.id,
        [c["word_id"] for c in s2["items"]],
        expected_step=10,
    )
    assert r2["new_step"] == 11  # Tum overdue bitti, adim ilerledi


def test_multi_course_isolation_and_reset(db_session, create_user, seed_course):
    """Kurs 1'de ilerlemek veya Kurs 1'i sifirlamak Kurs 2'yi etkilemez."""
    user = create_user("multi_course_user")
    c1, _u1, w1 = seed_course(name="Course 1", slug="c1", words_per_unit=[[("cat", "kedi")]])
    c2, _u2, w2 = seed_course(name="Course 2", slug="c2", words_per_unit=[[("dog", "kopek")]])

    s1 = start_session(db_session, user.id, c1.id)
    complete_session(db_session, user.id, c1.id, [w1[0].id], expected_step=s1["current_step"])
    # c2'nin acilabilmesi icin c1'deki kelimenin %100 Kalici (rep=8) olmasi gerekir
    db_session.get(UserWordProgress, (user.id, w1[0].id)).repetition_count = 8
    db_session.commit()

    s2 = start_session(db_session, user.id, c2.id)
    complete_session(db_session, user.id, c2.id, [w2[0].id], expected_step=s2["current_step"])

    assert db_session.get(UserCourseProgress, (user.id, c1.id)).current_step == 2
    assert db_session.get(UserCourseProgress, (user.id, c2.id)).current_step == 2

    # Sadece Kurs 1 sifirlanir
    reset_course_progress(db_session, user.id, c1.id)

    assert db_session.get(UserCourseProgress, (user.id, c1.id)) is None
    assert db_session.get(UserWordProgress, (user.id, w1[0].id)) is None
    assert db_session.get(UserCourseProgress, (user.id, c2.id)).current_step == 2
    assert db_session.get(UserWordProgress, (user.id, w2[0].id)).repetition_count == 1
