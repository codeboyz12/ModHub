"""The demo courses of `python -m app.seed` (SCRUM-19 T5: R13, R14; design §4).

The accounts, the printed counts and the production refusal are in tests/auth/test_seed.py.
"""

from collections import Counter, defaultdict
from datetime import time
from itertools import combinations
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from app import seed
from app.auth import User, seed_demo_people, seed_test_accounts
from app.courses import Counts, Course, CourseProgramme, ImportCounts, Section
from app.sync import CsvError, import_csv

# The presets of frontend/src/features/search/timeRanges.ts. The filter needs the whole section
# inside the range.
TIME_PRESETS = {
    "morning": (time(8, 30), time(12, 30)),
    "afternoon": (time(12, 30), time(16, 30)),
    "evening": (time(16, 30), time(23, 59)),
}


def run_seed(session: Session) -> ImportCounts:
    """What the command does inside its transaction."""
    seed_test_accounts(session)
    seed_demo_people(session)
    return import_csv(session, seed.COURSES_FILE)


@pytest.fixture
def seeded(db_session: Session) -> Session:
    run_seed(db_session)
    return db_session


def all_rows(session: Session) -> list[list[tuple]]:
    """Every column of every row of the seeded tables, `updated_at` included."""
    return [
        sorted((tuple(row) for row in session.execute(select(model.__table__))), key=repr)
        for model in (User, Course, Section, CourseProgramme)
    ]


def test_seeds_the_courses_and_people(seeded: Session) -> None:
    courses = list(seeded.scalars(select(Course)))
    assert len(courses) == 30
    assert {course.department for course in courses} == {"MTH"}

    sections = Counter(seeded.scalars(select(Section.course_id)))
    assert sections == {course.course_id: 2 for course in courses}

    roles = seeded.execute(select(User.role, func.count()).group_by(User.role))
    assert {role: count for role, count in roles} == {"instructor": 10, "student": 10, "admin": 1}


def test_every_course_has_its_own_detail(seeded: Session) -> None:
    # SCRUM-21/T10 compares embedding models on these texts.
    details = list(seeded.scalars(select(Course.detail)))
    assert all(details)
    assert len(set(details)) == 30


def test_second_run_changes_nothing(seeded: Session) -> None:
    # now() is the same during one transaction, so a rewritten row would show only with another
    # date here.
    seeded.execute(update(Course).values(updated_at=func.now() - func.make_interval(1)))
    before = all_rows(seeded)

    assert run_seed(seeded) == ImportCounts(courses=Counts(0, 0, 30), sections=Counts(0, 0, 60))
    seeded.expire_all()
    assert all_rows(seeded) == before


def test_second_run_overwrites_an_edited_course(seeded: Session) -> None:
    code, name = seeded.execute(select(Course.code, Course.name_th).limit(1)).one()
    seeded.execute(update(Course).where(Course.code == code).values(name_th="ชื่อที่แก้แล้ว"))
    seeded.expire_all()

    assert run_seed(seeded) == ImportCounts(courses=Counts(0, 1, 29), sections=Counts(0, 0, 60))
    assert seeded.scalar(select(Course.name_th).where(Course.code == code)) == name


def test_programmes_have_every_mix(seeded: Session) -> None:
    programmes: dict[int, set[str]] = {
        key: set() for key in seeded.scalars(select(Course.course_id))
    }
    for course_id, programme in seeded.execute(
        select(CourseProgramme.course_id, CourseProgramme.programme)
    ):
        programmes[course_id].add(programme)

    # An empty set is a course open to every programme.
    assert {frozenset(codes) for codes in programmes.values()} == {
        frozenset(),
        frozenset({"MTH"}),
        frozenset({"CS"}),
        frozenset({"MTH", "CS"}),
    }


def test_no_instructor_teaches_two_sections_at_once(seeded: Session) -> None:
    taught = defaultdict(list)
    for section in seeded.scalars(select(Section)):
        taught[section.instructor_id].append(section)

    assert taught.pop(None), "some sections have no instructor"
    assert len(taught) == 10
    for sections in taught.values():
        for one, other in combinations(sections, 2):
            assert (
                one.day_of_week != other.day_of_week
                or one.end_time <= other.start_time
                or other.end_time <= one.start_time
            ), f"sections {one.section_id} and {other.section_id} overlap"


@pytest.mark.parametrize("preset", TIME_PRESETS)
def test_every_time_preset_finds_sections_on_several_days(seeded: Session, preset: str) -> None:
    start, end = TIME_PRESETS[preset]
    days = seeded.scalars(
        select(Section.day_of_week).where(Section.start_time >= start, Section.end_time <= end)
    )
    assert set(days) >= {1, 2, 3, 4, 5}


def test_failed_import_leaves_no_account(
    migrated_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    empty = tmp_path / "empty.csv"
    empty.touch()
    monkeypatch.setattr(seed, "COURSES_FILE", empty)
    monkeypatch.setattr(seed, "get_engine", lambda: migrated_engine)

    with pytest.raises(CsvError):
        seed.main()

    # The accounts were added before the import, in the same transaction.
    with Session(migrated_engine) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 0
