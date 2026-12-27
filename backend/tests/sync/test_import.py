"""The course import: import_csv() and `python -m app.sync` (SCRUM-19 T4: R7, R8, R14; design §4).

Every file is written to tmp_path. The people are invented.
"""

import csv
import os
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime, time
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, func, pool, select, update
from sqlalchemy.orm import Session

from app.auth import User
from app.courses import Counts, Course, ImportCounts, Section, repository
from app.courses.models import CourseProgramme
from app.sync import CsvError, import_csv

BACKEND_DIR = Path(__file__).resolve().parents[2]
# now() is the same during one transaction, so tests move updated_at to this date first.
LONG_AGO = datetime(2020, 1, 1, tzinfo=UTC)
INSTRUCTOR = "SECRET-inst-1"
OTHER_INSTRUCTOR = "SECRET-inst-2"
STUDENT = "SECRET-student"
ADMIN = "SECRET-admin"


def make_row(**overrides: str) -> dict[str, str]:
    row = {
        "code": "MTH101",
        "name_th": "แคลคูลัส",
        "name_en": "Calculus",
        "detail": "ลิมิตและอนุพันธ์",
        "department": "MTH",
        "credits": "3",
        "programmes": "MTH;CS",
        "section_no": "1",
        "instructor_id": INSTRUCTOR,
        "day_of_week": "1",
        "start_time": "09:00",
        "end_time": "12:00",
    }
    return row | overrides


# Two courses, three sections. Section 1 of MTH202 differs from section 1 of MTH101, so matching
# sections by section_no alone fails.
ROWS = [
    make_row(),
    make_row(section_no="2", day_of_week="3", instructor_id=OTHER_INSTRUCTOR),
    make_row(code="MTH202", name_th="พีชคณิต", programmes="", day_of_week="2"),
]


@pytest.fixture
def write_csv(tmp_path: Path) -> Callable[[list[dict[str, str]]], Path]:
    def write(rows: list[dict[str, str]]) -> Path:
        path = tmp_path / "courses.csv"
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(make_row()))
            writer.writeheader()
            writer.writerows(rows)
        return path

    return write


def add_people(session: Session) -> None:
    session.add_all(
        [
            User(external_id=INSTRUCTOR, name="อ.หนึ่ง ทดสอบ", role="instructor"),
            User(external_id=OTHER_INSTRUCTOR, name="อ.สอง ทดสอบ", role="instructor"),
            User(external_id=STUDENT, name="นักศึกษา ทดสอบ", role="student"),
            User(external_id=ADMIN, name="ผู้ดูแล ทดสอบ", role="admin"),
        ]
    )
    session.flush()


@pytest.fixture
def run_import(
    db_session: Session, write_csv: Callable[[list[dict[str, str]]], Path]
) -> Callable[..., ImportCounts]:
    """Import these rows into the test database, which has the people above."""
    add_people(db_session)
    return lambda *rows: import_csv(db_session, write_csv(list(rows)))


def counts(courses: tuple[int, int, int], sections: tuple[int, int, int]) -> ImportCounts:
    return ImportCounts(courses=Counts(*courses), sections=Counts(*sections))


def programmes(session: Session, code: str = "MTH101") -> set[str]:
    statement = (
        select(CourseProgramme.programme)
        .join(Course, Course.course_id == CourseProgramme.course_id)
        .where(Course.code == code)
    )
    return set(session.scalars(statement))


def stored_sections(session: Session, code: str = "MTH101") -> dict[str, tuple]:
    """section_no → (instructor's external_id, day, start, end)."""
    statement = (
        select(
            Section.section_no,
            User.external_id,
            Section.day_of_week,
            Section.start_time,
            Section.end_time,
        )
        .join(Course, Course.course_id == Section.course_id)
        .outerjoin(User, User.user_id == Section.instructor_id)
        .where(Course.code == code)
    )
    return {row[0]: tuple(row[1:]) for row in session.execute(statement)}


def table_sizes(session: Session) -> tuple[int | None, ...]:
    return tuple(
        session.scalar(select(func.count()).select_from(model))
        for model in (Course, Section, CourseProgramme)
    )


def set_updated_at_long_ago(session: Session) -> None:
    session.execute(update(Course).values(updated_at=LONG_AGO))


def courses_with_new_updated_at(session: Session) -> set[str]:
    return set(session.scalars(select(Course.code).where(Course.updated_at != LONG_AGO)))


# R7: insert, skip, update


def test_first_run_inserts(db_session: Session, run_import: Callable[..., ImportCounts]) -> None:
    assert run_import(*ROWS) == counts((2, 0, 0), (3, 0, 0))

    course = db_session.scalars(select(Course).where(Course.code == "MTH101")).one()
    assert (course.name_th, course.name_en, course.detail) == (
        "แคลคูลัส",
        "Calculus",
        "ลิมิตและอนุพันธ์",
    )
    assert (course.department, course.credits) == ("MTH", 3)
    assert stored_sections(db_session) == {
        "1": (INSTRUCTOR, 1, time(9), time(12)),
        "2": (OTHER_INSTRUCTOR, 3, time(9), time(12)),
    }
    assert stored_sections(db_session, "MTH202") == {"1": (INSTRUCTOR, 2, time(9), time(12))}
    assert programmes(db_session) == {"MTH", "CS"}
    assert programmes(db_session, "MTH202") == set()


def test_same_file_again_skips_all(
    db_session: Session, run_import: Callable[..., ImportCounts]
) -> None:
    run_import(*ROWS)
    set_updated_at_long_ago(db_session)

    assert run_import(*ROWS) == counts((0, 0, 2), (0, 0, 3))
    assert courses_with_new_updated_at(db_session) == set()


@pytest.mark.parametrize(
    ("column", "value", "stored"),
    [
        ("name_th", "แคลคูลัส 1", "แคลคูลัส 1"),
        ("name_en", "Calculus I", "Calculus I"),
        ("name_en", "", None),
        ("detail", "ใหม่", "ใหม่"),
        ("detail", "", None),
        ("department", "STA", "STA"),
        ("credits", "4", 4),
    ],
)
def test_changed_course_is_updated(
    db_session: Session,
    run_import: Callable[..., ImportCounts],
    column: str,
    value: str,
    stored: object,
) -> None:
    run_import(*ROWS)
    set_updated_at_long_ago(db_session)

    changed = [row | {column: value} for row in ROWS[:2]]
    assert run_import(*changed, ROWS[2]) == counts((0, 1, 1), (0, 0, 3))

    statement = select(getattr(Course, column)).where(Course.code == "MTH101")
    assert db_session.scalar(statement) == stored
    assert courses_with_new_updated_at(db_session) == {"MTH101"}


@pytest.mark.parametrize(
    ("change", "stored"),
    [
        ({"instructor_id": OTHER_INSTRUCTOR}, (OTHER_INSTRUCTOR, 1, time(9), time(12))),
        ({"instructor_id": ""}, (None, 1, time(9), time(12))),
        ({"day_of_week": "5"}, (INSTRUCTOR, 5, time(9), time(12))),
        ({"start_time": "10:30"}, (INSTRUCTOR, 1, time(10, 30), time(12))),
        ({"end_time": "11:00"}, (INSTRUCTOR, 1, time(9), time(11))),
    ],
)
def test_changed_section_is_updated_and_its_course_skipped(
    db_session: Session,
    run_import: Callable[..., ImportCounts],
    change: dict[str, str],
    stored: tuple,
) -> None:
    run_import(*ROWS)
    set_updated_at_long_ago(db_session)

    assert run_import(ROWS[0] | change, *ROWS[1:]) == counts((0, 0, 2), (0, 1, 2))
    assert stored_sections(db_session)["1"] == stored
    assert courses_with_new_updated_at(db_session) == set()


def test_new_section_of_a_stored_course(
    db_session: Session, run_import: Callable[..., ImportCounts]
) -> None:
    run_import(ROWS[0])

    assert run_import(ROWS[0], ROWS[1]) == counts((0, 0, 1), (1, 0, 1))
    assert set(stored_sections(db_session)) == {"1", "2"}


def test_what_is_not_in_the_file_stays(
    db_session: Session, run_import: Callable[..., ImportCounts]
) -> None:
    run_import(*ROWS)
    before = stored_sections(db_session), stored_sections(db_session, "MTH202")

    # Section 2 of MTH101 and the whole of MTH202 are missing.
    assert run_import(ROWS[0]) == counts((0, 0, 1), (0, 0, 1))
    assert (stored_sections(db_session), stored_sections(db_session, "MTH202")) == before


# R14: the programme list is replaced as a whole


@pytest.mark.parametrize(
    ("value", "stored"), [("CS;STA", {"CS", "STA"}), ("MTH", {"MTH"}), ("", set())]
)
def test_import_replaces_programmes(
    db_session: Session, run_import: Callable[..., ImportCounts], value: str, stored: set[str]
) -> None:
    other = make_row(code="MTH303", programmes="PHY")
    run_import(ROWS[0], other)
    set_updated_at_long_ago(db_session)

    assert run_import(ROWS[0] | {"programmes": value}, other) == counts((0, 1, 1), (0, 0, 2))
    assert programmes(db_session) == stored
    assert programmes(db_session, "MTH303") == {"PHY"}
    assert courses_with_new_updated_at(db_session) == {"MTH101"}


def test_programme_order_is_not_a_change(run_import: Callable[..., ImportCounts]) -> None:
    run_import(ROWS[0])

    assert run_import(ROWS[0] | {"programmes": "CS;MTH"}) == counts((0, 0, 1), (0, 0, 1))


# R8: nothing is written on a failure


@pytest.mark.parametrize(
    "change",
    [{"credits": "x"}, {"instructor_id": STUDENT}, {"instructor_id": ADMIN}],
    ids=["credits", "student", "admin"],
)
def test_bad_file_writes_nothing(
    db_session: Session, run_import: Callable[..., ImportCounts], change: dict[str, str]
) -> None:
    with pytest.raises(CsvError) as error:
        run_import(ROWS[0], ROWS[2] | change)

    assert error.value.row == 3
    assert "SECRET" not in str(error.value)
    assert table_sizes(db_session) == (0, 0, 0)


def test_failure_halfway_writes_nothing(
    db_session: Session,
    run_import: Callable[..., ImportCounts],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(session: Session, sections: list[Section]) -> None:
        # The courses and programmes are written by now: only a rollback can remove them.
        assert table_sizes(session) == (2, 0, 2)
        raise RuntimeError("halfway")

    monkeypatch.setattr(repository, "insert_sections", fail)
    with pytest.raises(RuntimeError, match="halfway"), db_session.begin_nested():
        run_import(*ROWS)

    assert table_sizes(db_session) == (0, 0, 0)


def test_import_does_not_commit(
    db_session: Session, run_import: Callable[..., ImportCounts]
) -> None:
    run_import(*ROWS)
    assert table_sizes(db_session) == (2, 3, 2)

    # A commit inside import_csv would keep the rows.
    db_session.rollback()
    assert table_sizes(db_session) == (0, 0, 0)


def test_reads_do_not_grow_with_the_file(
    db_session: Session, run_import: Callable[..., ImportCounts]
) -> None:
    many = [make_row(code=f"MTH{n}", section_no=s) for n in range(100, 130) for s in ("1", "2")]
    run_import(*many)
    db_session.expire_all()  # As in a new process: nothing is loaded yet.
    statements: list[str] = []

    def record(_conn, _cursor, statement: str, *_: object) -> None:
        statements.append(statement)

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", record)
    try:
        assert run_import(*many) == counts((0, 0, 30), (0, 0, 60))
    finally:
        event.remove(connection, "before_cursor_execute", record)

    # Instructors, courses, programmes and sections.
    assert len([sql for sql in statements if sql.startswith("SELECT")]) == 4
    assert not [sql for sql in statements if sql.startswith(("INSERT", "UPDATE"))]


# The command


def run_command(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Like the `backend_module` fixture, for a command that should fail: that one needs exit 0."""
    return subprocess.run(
        [sys.executable, "-m", "app.sync", *args],
        cwd=BACKEND_DIR,
        env={**os.environ, "DATABASE_URL": database_url, "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


@pytest.fixture
def command_database_url(
    backend_module: Callable[..., subprocess.CompletedProcess[str]], empty_database_url: str
) -> str:
    """A migrated database with the people committed, for a command in its own process."""
    backend_module(empty_database_url, "-m", "app.migrate")
    engine = create_engine(empty_database_url, poolclass=pool.NullPool)
    with Session(engine) as session, session.begin():
        add_people(session)
    return empty_database_url


def committed_sizes(database_url: str) -> tuple[int | None, ...]:
    with Session(create_engine(database_url, poolclass=pool.NullPool)) as session:
        return table_sizes(session)


def test_command_commits_and_prints_only_the_counts(
    backend_module: Callable[..., subprocess.CompletedProcess[str]],
    command_database_url: str,
    write_csv: Callable[[list[dict[str, str]]], Path],
) -> None:
    path = str(write_csv(ROWS))
    first = backend_module(command_database_url, "-m", "app.sync", path)
    second = backend_module(command_database_url, "-m", "app.sync", path)

    assert first.stderr == ""
    assert first.stdout.splitlines() == [
        "Courses: 2 inserted, 0 updated, 0 skipped",
        "Sections: 3 inserted, 0 updated, 0 skipped",
    ]
    assert second.stderr == ""
    assert second.stdout.splitlines() == [
        "Courses: 0 inserted, 0 updated, 2 skipped",
        "Sections: 0 inserted, 0 updated, 3 skipped",
    ]
    assert committed_sizes(command_database_url) == (2, 3, 2)


def test_command_reports_a_bad_file(
    command_database_url: str, write_csv: Callable[[list[dict[str, str]]], Path]
) -> None:
    result = run_command(
        command_database_url, str(write_csv([ROWS[0], ROWS[1] | {"instructor_id": STUDENT}]))
    )

    assert (result.returncode, result.stdout) == (1, "")
    # The exact line, so no traceback and no external_id.
    assert result.stderr.splitlines() == [
        "Import failed, nothing was written: row 3: instructor_id is not a known instructor"
    ]
    assert committed_sizes(command_database_url) == (0, 0, 0)


def test_command_reports_a_missing_file(command_database_url: str, tmp_path: Path) -> None:
    missing = tmp_path / "ไม่มี.csv"
    result = run_command(command_database_url, str(missing))

    assert (result.returncode, result.stdout) == (1, "")
    assert result.stderr.splitlines() == [f"Cannot read {missing}: No such file or directory"]


def test_command_reports_a_folder(command_database_url: str, tmp_path: Path) -> None:
    result = run_command(command_database_url, str(tmp_path))

    assert (result.returncode, result.stdout) == (1, "")
    assert len(result.stderr.splitlines()) == 1
    assert result.stderr.startswith(f"Cannot read {tmp_path}: ")


def test_command_without_a_file_shows_the_usage() -> None:
    # Nothing listens on port 1: the arguments are checked before anything connects.
    result = run_command("postgresql+psycopg://nobody@127.0.0.1:1/none")

    assert result.returncode == 2
    assert result.stderr.startswith("usage: python -m app.sync")
