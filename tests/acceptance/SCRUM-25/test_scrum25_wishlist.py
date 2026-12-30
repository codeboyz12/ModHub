"""SCRUM-25 AC1: ตาราง wishlist (student_id, course_id, created_at) มี unique pair"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def save(db, student, course):
    """Put `course` in the wishlist of `student`."""
    db.execute(
        text(
            "INSERT INTO wishlists (student_id, course_id) "
            "SELECT user_id, course_id FROM users, courses "
            "WHERE external_id = :student AND code = :course"
        ),
        {"student": student, "course": course},
    )


def saved(db):
    """Every (student, course) in the table, in order."""
    rows = db.execute(
        text(
            "SELECT external_id, code FROM wishlists "
            "JOIN users ON user_id = student_id "
            "JOIN courses USING (course_id) "
            "ORDER BY external_id, code"
        )
    )
    return [(student, course) for student, course in rows]


def test_ac1_wishlist_records_student_course_and_time(demo_data):
    save(demo_data, "student1", "MTH211")

    row = demo_data.execute(text("SELECT * FROM wishlists")).mappings().one()
    assert set(row) == {"student_id", "course_id", "created_at"}
    assert row["created_at"] is not None


def test_ac1_same_student_cannot_save_same_course_twice(demo_data):
    save(demo_data, "student1", "MTH211")

    with pytest.raises(IntegrityError, match="duplicate key"):
        with demo_data.begin_nested():
            save(demo_data, "student1", "MTH211")

    assert saved(demo_data) == [("student1", "MTH211")]


def test_ac1_other_pairs_can_be_saved(demo_data):
    save(demo_data, "student1", "MTH211")
    save(demo_data, "student1", "MTH224")
    save(demo_data, "student2", "MTH211")

    assert saved(demo_data) == [
        ("student1", "MTH211"),
        ("student1", "MTH224"),
        ("student2", "MTH211"),
    ]
    