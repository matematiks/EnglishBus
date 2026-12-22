from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import create_sqlite_engine, get_db, init_db
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models.entities import Course, Unit, User, Word


@pytest.fixture()
def db_session(tmp_path) -> Session:
    db_file = tmp_path / "test_englishbus.db"
    engine = create_sqlite_engine(f"sqlite:///{db_file}")
    init_db(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: Session):
    app = create_app()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def create_user(db_session: Session):
    def _create(
        username: str = "student1",
        password: str = "secret123",
        role: str = "student",
        approval_status: str = "approved",
        teacher_code: str | None = None,
    ) -> User:
        user = User(
            username=username,
            password_hash=hash_password(password),
            role=role,
            approval_status=approval_status,
            teacher_code=teacher_code,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create


@pytest.fixture()
def auth_headers():
    def _headers(user: User) -> dict[str, str]:
        token = create_access_token(user_id=user.id, username=user.username, role=user.role)
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture()
def seed_course(db_session: Session):
    def _seed(
        name: str = "A1 Test",
        slug: str = "a1-test",
        words_per_unit: list[list[tuple[str, str]]] | None = None,
        lock_units: bool = False,
    ) -> tuple[Course, list[Unit], list[Word]]:
        if words_per_unit is None:
            words_per_unit = [
                [("I", "ben"), ("am", "olmak"), ("here", "burada")],
            ]

        course = Course(
            name=name,
            slug=slug,
            level="A1",
            lock_units=lock_units,
            is_published=True,
        )
        db_session.add(course)
        db_session.flush()

        units: list[Unit] = []
        words: list[Word] = []
        order_counter = 1
        for u_idx, word_pairs in enumerate(words_per_unit, start=1):
            unit = Unit(
                course_id=course.id,
                name=f"Unit {u_idx}",
                stop_label=f"Stop {u_idx:02d}",
                order_number=u_idx,
            )
            db_session.add(unit)
            db_session.flush()
            units.append(unit)

            for eng, tr in word_pairs:
                w = Word(
                    course_id=course.id,
                    unit_id=unit.id,
                    english=eng,
                    turkish=tr,
                    order_number=order_counter,
                )
                db_session.add(w)
                db_session.flush()
                words.append(w)
                order_counter += 1

        db_session.commit()
        return course, units, words

    return _seed
