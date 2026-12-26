"""The reviews table of migration 0005 and its model (SCRUM-30 R1, R4 to R8)."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import (
    BigInteger,
    DateTime,
    Engine,
    SmallInteger,
    String,
    delete,
    func,
    insert,
    inspect,
    select,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import User
from app.courses.models import Course
from app.reviews.models import Review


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


def write_review(
    db_session: Session,
    student_id: uuid.UUID,
    course_id: int,
    rating: int = 4,
    review_text: str = "สอนดี",
) -> int:
    # A Core insert, so the session's identity map never hides a duplicate from the database.
    query = insert(Review).values(
        student_id=student_id, course_id=course_id, rating=rating, review_text=review_text
    )
    return db_session.scalars(query.returning(Review.review_id)).one()


def review_count(db_session: Session) -> int:
    return db_session.scalars(select(func.count()).select_from(Review)).one()


def course_exists(db_session: Session, course_id: int) -> bool:
    # A query, not Session.get: the identity map would still hold a deleted course.
    query = select(func.count()).select_from(Course).where(Course.course_id == course_id)
    return db_session.scalar(query) == 1


def test_table_exists_after_migration(migrated_engine: Engine) -> None:
    # R6: `python -m app.migrate` (run by the fixture) creates the table as docs/erd.md says.
    inspector = inspect(migrated_engine)
    assert "reviews" in inspector.get_table_names()

    columns = {column["name"]: column for column in inspector.get_columns("reviews")}
    assert set(columns) == {
        "review_id",
        "course_id",
        "student_id",
        "rating",
        "review_text",
        "created_at",
        "updated_at",
    }
    assert isinstance(columns["review_id"]["type"], BigInteger)
    assert isinstance(columns["course_id"]["type"], BigInteger)
    assert isinstance(columns["student_id"]["type"], UUID)
    assert isinstance(columns["rating"]["type"], SmallInteger)
    assert isinstance(columns["review_text"]["type"], String)
    assert columns["review_text"]["type"].length == 2000
    for name in ("created_at", "updated_at"):
        assert isinstance(columns[name]["type"], DateTime)
        assert columns[name]["type"].timezone is True
    # Only the student may be null: a deleted student leaves the review behind (Q4).
    assert {name for name, column in columns.items() if column["nullable"]} == {"student_id"}

    assert inspector.get_pk_constraint("reviews")["constrained_columns"] == ["review_id"]

    foreign_keys = {
        tuple(fk["constrained_columns"]): fk for fk in inspector.get_foreign_keys("reviews")
    }
    assert set(foreign_keys) == {("student_id",), ("course_id",)}
    student_fk = foreign_keys[("student_id",)]
    assert (student_fk["referred_table"], student_fk["referred_columns"]) == (
        "users",
        ["user_id"],
    )
    assert student_fk["options"].get("ondelete") == "SET NULL"
    course_fk = foreign_keys[("course_id",)]
    assert (course_fk["referred_table"], course_fk["referred_columns"]) == (
        "courses",
        ["course_id"],
    )
    assert course_fk["options"].get("ondelete") == "RESTRICT"

    # Q2: one review per student and course.
    unique = [item["column_names"] for item in inspector.get_unique_constraints("reviews")]
    assert unique == [["student_id", "course_id"]]

    # course_id has an index of its own, for reading the reviews of one course (SCRUM-31).
    indexes = {tuple(index["column_names"]) for index in inspector.get_indexes("reviews")}
    assert ("course_id",) in indexes


def test_defaults(db_session: Session) -> None:
    # R1 with Q6: the database sets the key and both timestamps.
    student_id = add_student(db_session)
    course_id = add_course(db_session)
    review_id = write_review(db_session, student_id, course_id, rating=5, review_text="ดีมาก")

    row = db_session.scalars(select(Review)).one()
    assert (row.review_id, row.student_id, row.course_id) == (review_id, student_id, course_id)
    assert (row.rating, row.review_text) == (5, "ดีมาก")
    # now() is the start time of the transaction, the same for every call inside it.
    now = db_session.scalar(select(func.now()))
    assert row.created_at.tzinfo is not None
    assert row.updated_at.tzinfo is not None
    assert row.created_at == row.updated_at == now


def test_editing_a_review_moves_updated_at_only(db_session: Session) -> None:
    # now() is the same for the whole transaction, so the review starts with times in the past.
    past = datetime(2026, 1, 1, tzinfo=UTC)
    review = Review(
        student_id=add_student(db_session),
        course_id=add_course(db_session),
        rating=2,
        review_text="สอนดี",
        created_at=past,
        updated_at=past,
    )
    db_session.add(review)
    db_session.flush()

    review.rating = 5
    db_session.flush()

    # Read the row back from the database, not from the session.
    db_session.refresh(review)
    assert review.rating == 5
    assert review.created_at == past
    assert review.updated_at == db_session.scalar(select(func.now()))
    assert review.updated_at > past


def test_one_review_per_student_and_course(db_session: Session) -> None:
    # R1 with Q2: only the pair is unique.
    first_student = add_student(db_session, "student-a")
    second_student = add_student(db_session, "student-b")
    first_course = add_course(db_session, "MTH231")
    second_course = add_course(db_session, "MTH232")
    write_review(db_session, first_student, first_course)
    write_review(db_session, first_student, second_course)
    write_review(db_session, second_student, first_course)

    with pytest.raises(IntegrityError, match="reviews_student_id_course_id_key"):
        with db_session.begin_nested():
            write_review(db_session, first_student, first_course)

    assert review_count(db_session) == 3


@pytest.mark.parametrize("rating", [1, 5])
def test_rating_1_to_5_is_accepted(db_session: Session, rating: int) -> None:
    # R4 with Q1: both ends of the scale are allowed.
    write_review(db_session, add_student(db_session), add_course(db_session), rating=rating)

    assert db_session.scalars(select(Review.rating)).one() == rating


@pytest.mark.parametrize("rating", [0, 6])
def test_rating_outside_1_to_5_is_refused(db_session: Session, rating: int) -> None:
    # R4 with Q1.
    student_id = add_student(db_session)
    course_id = add_course(db_session)

    with pytest.raises(IntegrityError, match="reviews_rating_check"):
        with db_session.begin_nested():
            write_review(db_session, student_id, course_id, rating=rating)

    assert review_count(db_session) == 0


def test_review_text_length_limit(db_session: Session) -> None:
    # R5 with Q3: the limit counts characters, not bytes, so Thai text gets all 2,000.
    student_id = add_student(db_session)
    first_course = add_course(db_session, "MTH231")
    second_course = add_course(db_session, "MTH232")
    write_review(db_session, student_id, first_course, review_text="ก" * 2000)

    with pytest.raises(DataError, match="value too long"):
        with db_session.begin_nested():
            write_review(db_session, student_id, second_course, review_text="ก" * 2001)

    assert db_session.scalars(select(Review.review_text)).all() == ["ก" * 2000]


@pytest.mark.parametrize(
    ("missing", "constraint"),
    [("student", "reviews_student_id_fkey"), ("course", "reviews_course_id_fkey")],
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
            write_review(db_session, student_id, course_id)


def test_deleting_a_reviewed_course_is_refused(db_session: Session) -> None:
    # R7 with Q4: on delete restrict for the course.
    student_id = add_student(db_session)
    reviewed = add_course(db_session, "MTH231")
    not_reviewed = add_course(db_session, "MTH232")
    write_review(db_session, student_id, reviewed)

    with pytest.raises(IntegrityError, match="reviews_course_id_fkey"):
        with db_session.begin_nested():
            db_session.execute(delete(Course).where(Course.course_id == reviewed))

    assert course_exists(db_session, reviewed)
    assert review_count(db_session) == 1

    # A course without a review can still be deleted.
    db_session.execute(delete(Course).where(Course.course_id == not_reviewed))
    assert not course_exists(db_session, not_reviewed)


def test_deleting_the_student_keeps_the_review(db_session: Session) -> None:
    # R8 with Q4: on delete set null for the student. Two students of one course, because the
    # unique pair must not refuse the second null (design §4).
    first_student = add_student(db_session, "student-a")
    second_student = add_student(db_session, "student-b")
    course_id = add_course(db_session)
    write_review(db_session, first_student, course_id, rating=2, review_text="ยาก")
    write_review(db_session, second_student, course_id, rating=5, review_text="สนุก")

    db_session.execute(delete(User).where(User.user_id.in_([first_student, second_student])))

    rows = db_session.execute(
        select(Review.student_id, Review.course_id, Review.rating, Review.review_text).order_by(
            Review.rating
        )
    )
    assert [tuple(row) for row in rows] == [
        (None, course_id, 2, "ยาก"),
        (None, course_id, 5, "สนุก"),
    ]


def test_repr_leaves_out_student_id() -> None:
    # Design §6: a review printed in an error message or a log does not name its author.
    student_id = uuid.uuid4()
    review = Review(
        review_id=7, course_id=3, student_id=student_id, rating=4, review_text="ฉันชื่อสมชาย"
    )

    shown = repr(review)

    assert shown == "Review(review_id=7, course_id=3, rating=4)"
    assert "student_id" not in shown
    assert str(student_id) not in shown
