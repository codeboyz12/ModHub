"""The courses, sections and course_programmes tables of migration 0003 (SCRUM-19 R1, R2, R14)."""

from datetime import time

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import User
from app.courses.models import Course, CourseProgramme, Section


def make_course(code: str = "MTH231", **fields: object) -> Course:
    values: dict[str, object] = {
        "code": code,
        "name_th": "พีชคณิตเชิงเส้น",
        "department": "MTH",
        "credits": 3,
    }
    return Course(**(values | fields))


def make_section(course: Course, section_no: str = "1", **fields: object) -> Section:
    values: dict[str, object] = {
        "course_id": course.course_id,
        "section_no": section_no,
        "day_of_week": 1,
        "start_time": time(9, 0),
        "end_time": time(12, 0),
    }
    return Section(**(values | fields))


def add_course(db_session: Session, code: str = "MTH231", **fields: object) -> Course:
    course = make_course(code, **fields)
    db_session.add(course)
    db_session.flush()
    return course


def count(db_session: Session, model: type) -> int:
    return db_session.scalar(select(func.count()).select_from(model)) or 0


def test_course_keeps_every_field(db_session: Session) -> None:
    # R1: course_id, code, both names, detail, department and credits.
    course = add_course(
        db_session,
        name_en="Linear Algebra",
        detail="เวกเตอร์และเมทริกซ์\n\nปริภูมิเวกเตอร์",
        credits=0,
    )
    db_session.expire_all()

    assert isinstance(course.course_id, int)
    assert (course.code, course.name_th, course.name_en) == (
        "MTH231",
        "พีชคณิตเชิงเส้น",
        "Linear Algebra",
    )
    assert course.detail == "เวกเตอร์และเมทริกซ์\n\nปริภูมิเวกเตอร์"
    assert (course.department, course.credits) == ("MTH", 0)
    assert course.created_at.tzinfo is not None
    assert course.updated_at.tzinfo is not None


def test_english_name_and_detail_may_be_null(db_session: Session) -> None:
    course = add_course(db_session)
    db_session.expire_all()

    assert course.name_en is None
    assert course.detail is None


def test_course_code_is_unique(db_session: Session) -> None:
    # R1: a course is found by its code, so two courses never share one.
    add_course(db_session, "MTH231")

    with pytest.raises(IntegrityError, match="courses_code_key"):
        with db_session.begin_nested():
            add_course(db_session, "MTH231", name_th="วิชาอื่น")


def test_credits_are_not_negative(db_session: Session) -> None:
    # The contract gives credits a minimum of 0.
    with pytest.raises(IntegrityError, match="courses_credits_check"):
        with db_session.begin_nested():
            add_course(db_session, credits=-1)


def test_section_keeps_every_field(db_session: Session) -> None:
    # R2: section_id, course_id, instructor, day_of_week, start_time and end_time.
    instructor = User(external_id="instructor-account", name="อาจารย์ทดสอบ", role="instructor")
    db_session.add(instructor)
    course = add_course(db_session)
    section = make_section(
        course,
        "2",
        instructor_id=instructor.user_id,
        day_of_week=7,
        start_time=time(13, 30),
        end_time=time(16, 30),
    )
    db_session.add(section)
    db_session.flush()
    db_session.expire_all()

    assert isinstance(section.section_id, int)
    assert (section.course_id, section.section_no) == (course.course_id, "2")
    assert section.instructor_id == instructor.user_id
    assert section.day_of_week == 7
    assert (section.start_time, section.end_time) == (time(13, 30), time(16, 30))


@pytest.mark.parametrize("day", [1, 7])
def test_day_of_week_one_to_seven_is_accepted(db_session: Session, day: int) -> None:
    course = add_course(db_session)
    db_session.add(make_section(course, day_of_week=day))
    db_session.flush()


@pytest.mark.parametrize("day", [0, 8])
def test_day_of_week_outside_one_to_seven_is_rejected(db_session: Session, day: int) -> None:
    # R2 with SCRUM-19 Q3: ISO days, 1 is Monday and 7 is Sunday.
    course = add_course(db_session)

    with pytest.raises(IntegrityError, match="sections_day_of_week_check"):
        with db_session.begin_nested():
            db_session.add(make_section(course, day_of_week=day))


@pytest.mark.parametrize("end", [time(9, 0), time(8, 30)])
def test_end_time_must_be_after_start_time(db_session: Session, end: time) -> None:
    course = add_course(db_session)

    with pytest.raises(IntegrityError, match="sections_end_after_start_check"):
        with db_session.begin_nested():
            db_session.add(make_section(course, start_time=time(9, 0), end_time=end))


def test_section_number_is_unique_within_a_course(db_session: Session) -> None:
    first = add_course(db_session, "MTH231")
    second = add_course(db_session, "MTH232")
    db_session.add_all([make_section(first, "1"), make_section(second, "1")])
    db_session.flush()

    with pytest.raises(IntegrityError, match="sections_course_id_section_no_key"):
        with db_session.begin_nested():
            db_session.add(make_section(first, "1", day_of_week=3))


def test_section_needs_an_existing_course(db_session: Session) -> None:
    with pytest.raises(IntegrityError, match="sections_course_id_fkey"):
        with db_session.begin_nested():
            db_session.add(
                Section(
                    course_id=999_999,
                    section_no="1",
                    day_of_week=1,
                    start_time=time(9, 0),
                    end_time=time(12, 0),
                )
            )


def test_sections_go_with_their_course(db_session: Session) -> None:
    # On delete cascade: a section has no meaning without its course.
    course = add_course(db_session)
    db_session.add_all([make_section(course, "1"), make_section(course, "2")])
    db_session.flush()

    db_session.execute(delete(Course).where(Course.course_id == course.course_id))

    assert count(db_session, Section) == 0


def test_section_may_have_no_instructor(db_session: Session) -> None:
    # Registrar rows may name no instructor that has an account (SCRUM-19 design §9).
    course = add_course(db_session)
    section = make_section(course)
    db_session.add(section)
    db_session.flush()
    db_session.expire_all()

    assert section.instructor_id is None


def test_instructor_must_be_an_existing_user(db_session: Session) -> None:
    # SCRUM-19 Q5: instructor_id is a foreign key to users.
    course = add_course(db_session)

    with pytest.raises(IntegrityError, match="sections_instructor_id_fkey"):
        with db_session.begin_nested():
            db_session.add(
                make_section(course, instructor_id="00000000-0000-4000-8000-000000000000")
            )


def test_section_stays_when_its_instructor_is_deleted(db_session: Session) -> None:
    # On delete set null: the section stays and only loses its instructor.
    instructor = User(external_id="leaving-instructor", name="อาจารย์ทดสอบ", role="instructor")
    db_session.add(instructor)
    course = add_course(db_session)
    section = make_section(course, instructor_id=instructor.user_id)
    db_session.add(section)
    db_session.flush()

    db_session.execute(delete(User).where(User.user_id == instructor.user_id))
    db_session.expire_all()

    assert count(db_session, Section) == 1
    assert section.instructor_id is None


def test_course_programmes(db_session: Session) -> None:
    # R14: the programmes a course is open to. A course without any row is open to all.
    limited = add_course(db_session, "MTH231")
    open_to_all = add_course(db_session, "MTH232")
    db_session.add_all(
        [
            CourseProgramme(course_id=limited.course_id, programme="MTH"),
            CourseProgramme(course_id=limited.course_id, programme="STA"),
        ]
    )
    db_session.flush()

    def programmes_of(course: Course) -> set[str]:
        query = select(CourseProgramme.programme).where(
            CourseProgramme.course_id == course.course_id
        )
        return set(db_session.scalars(query))

    assert programmes_of(limited) == {"MTH", "STA"}
    assert programmes_of(open_to_all) == set()


def test_course_lists_a_programme_once(db_session: Session) -> None:
    course = add_course(db_session)
    db_session.add(CourseProgramme(course_id=course.course_id, programme="MTH"))
    db_session.flush()

    with pytest.raises(IntegrityError, match="course_programmes_pkey"):
        with db_session.begin_nested():
            db_session.add(CourseProgramme(course_id=course.course_id, programme="MTH"))


def test_programmes_need_an_existing_course(db_session: Session) -> None:
    with pytest.raises(IntegrityError, match="course_programmes_course_id_fkey"):
        with db_session.begin_nested():
            db_session.add(CourseProgramme(course_id=999_999, programme="MTH"))


def test_programmes_go_with_their_course(db_session: Session) -> None:
    course = add_course(db_session)
    db_session.add(CourseProgramme(course_id=course.course_id, programme="MTH"))
    db_session.flush()

    db_session.execute(delete(Course).where(Course.course_id == course.course_id))

    assert count(db_session, CourseProgramme) == 0
