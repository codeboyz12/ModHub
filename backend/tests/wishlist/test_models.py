"""The wishlists table of migration 0004 (SCRUM-25 R1 to R6)."""

import uuid

import pytest
from sqlalchemy import BigInteger, DateTime, Engine, delete, func, insert, inspect, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import User
from app.courses.models import Course
from app.wishlist.models import Wishlist


def add_student(db_session: Session, account: str = "student-a") -> uuid.UUID:
    student = User(external_id=account, name="นักศึกษาทดสอบ", role="student")
    db_session.add(student)
    db_session.flush()
    return student.user_id


def add_course(db_session: Session, code: str = "MTH231") -> int:
    course = Course(code=code, name_th="พีชคณิตเชิงเส้น", department="MTH", credits=3)
    db_session.add(course)
    db_session.flush()
    return course.course_id


def save(db_session: Session, student_id: uuid.UUID, course_id: int) -> None:
    # A Core insert, so the session's identity map never hides a duplicate from the database.
    db_session.execute(insert(Wishlist).values(student_id=student_id, course_id=course_id))


def saved_pairs(db_session: Session) -> set[tuple[uuid.UUID, int]]:
    rows = db_session.execute(select(Wishlist.student_id, Wishlist.course_id))
    return {(row.student_id, row.course_id) for row in rows}


def course_exists(db_session: Session, course_id: int) -> bool:
    # A query, not Session.get: the identity map would still hold a deleted course.
    query = select(func.count()).select_from(Course).where(Course.course_id == course_id)
    return db_session.scalar(query) == 1


def test_table_exists_after_migration(migrated_engine: Engine) -> None:
    # R4: `python -m app.migrate` (run by the fixture) creates the table as docs/erd.md says.
    inspector = inspect(migrated_engine)
    assert "wishlists" in inspector.get_table_names()

    columns = {column["name"]: column for column in inspector.get_columns("wishlists")}
    assert set(columns) == {"student_id", "course_id", "created_at"}
    assert isinstance(columns["student_id"]["type"], UUID)
    assert isinstance(columns["course_id"]["type"], BigInteger)
    assert isinstance(columns["created_at"]["type"], DateTime)
    assert columns["created_at"]["type"].timezone is True
    assert not any(column["nullable"] for column in columns.values())

    # Q3: the pair is the primary key. student_id comes first, so it also serves
    # "the wishlist of one student" (Q2).
    primary_key = inspector.get_pk_constraint("wishlists")
    assert primary_key["constrained_columns"] == ["student_id", "course_id"]

    foreign_keys = {
        tuple(fk["constrained_columns"]): fk for fk in inspector.get_foreign_keys("wishlists")
    }
    assert set(foreign_keys) == {("student_id",), ("course_id",)}
    student_fk = foreign_keys[("student_id",)]
    assert (student_fk["referred_table"], student_fk["referred_columns"]) == (
        "users",
        ["user_id"],
    )
    assert student_fk["options"].get("ondelete") == "CASCADE"
    course_fk = foreign_keys[("course_id",)]
    assert (course_fk["referred_table"], course_fk["referred_columns"]) == (
        "courses",
        ["course_id"],
    )
    assert course_fk["options"].get("ondelete") == "RESTRICT"

    # Q2: course_id has an index of its own, for counting the students per course (SCRUM-35).
    indexes = {tuple(index["column_names"]) for index in inspector.get_indexes("wishlists")}
    assert ("course_id",) in indexes


def test_created_at_defaults_to_now(db_session: Session) -> None:
    # R1 with Q4: timestamptz, set by the database when the row is added.
    student_id = add_student(db_session)
    course_id = add_course(db_session)
    save(db_session, student_id, course_id)

    row = db_session.scalars(select(Wishlist)).one()
    assert (row.student_id, row.course_id) == (student_id, course_id)
    assert row.created_at.tzinfo is not None
    # now() is the start time of the transaction, the same for every call inside it.
    assert row.created_at == db_session.scalar(select(func.now()))


def test_duplicate_pair_is_rejected(db_session: Session) -> None:
    # R2, R3: a student saves a course once. Only the pair is unique.
    first_student = add_student(db_session, "student-a")
    second_student = add_student(db_session, "student-b")
    first_course = add_course(db_session, "MTH231")
    second_course = add_course(db_session, "MTH232")
    save(db_session, first_student, first_course)
    save(db_session, first_student, second_course)
    save(db_session, second_student, first_course)
    before = saved_pairs(db_session)

    with pytest.raises(IntegrityError, match="wishlists_pkey"):
        with db_session.begin_nested():
            save(db_session, first_student, first_course)

    assert saved_pairs(db_session) == before


@pytest.mark.parametrize(
    ("missing", "constraint"),
    [("student", "wishlists_student_id_fkey"), ("course", "wishlists_course_id_fkey")],
)
def test_student_and_course_must_exist(db_session: Session, missing: str, constraint: str) -> None:
    # R1: both columns are foreign keys.
    student_id = add_student(db_session)
    course_id = add_course(db_session)
    if missing == "student":
        student_id = uuid.UUID("00000000-0000-4000-8000-000000000000")
    else:
        course_id = 999_999

    with pytest.raises(IntegrityError, match=constraint):
        with db_session.begin_nested():
            save(db_session, student_id, course_id)


def test_deleting_the_student_deletes_the_rows(db_session: Session) -> None:
    # R5 with Q1: on delete cascade for the student.
    leaving = add_student(db_session, "student-a")
    staying = add_student(db_session, "student-b")
    first_course = add_course(db_session, "MTH231")
    second_course = add_course(db_session, "MTH232")
    save(db_session, leaving, first_course)
    save(db_session, leaving, second_course)
    save(db_session, staying, first_course)

    db_session.execute(delete(User).where(User.user_id == leaving))

    assert saved_pairs(db_session) == {(staying, first_course)}


def test_deleting_a_saved_course_is_refused(db_session: Session) -> None:
    # R6 with Q1: on delete restrict for the course, until SCRUM-33 agrees a delete flow.
    student_id = add_student(db_session)
    saved = add_course(db_session, "MTH231")
    not_saved = add_course(db_session, "MTH232")
    save(db_session, student_id, saved)

    with pytest.raises(IntegrityError, match="wishlists_course_id_fkey"):
        with db_session.begin_nested():
            db_session.execute(delete(Course).where(Course.course_id == saved))

    assert course_exists(db_session, saved)
    assert saved_pairs(db_session) == {(student_id, saved)}

    # A course that nobody saved can still be deleted.
    db_session.execute(delete(Course).where(Course.course_id == not_saved))
    assert not course_exists(db_session, not_saved)
