"""Business logic of the course import: a CSV file into the course tables (SCRUM-19 R7, R8)."""

from pathlib import Path

from sqlalchemy.orm import Session

from app.auth import get_instructor_ids
from app.courses import ImportCounts, SectionImport, upsert_courses
from app.sync.csv_source import read_csv


def import_csv(session: Session, path: Path) -> ImportCounts:
    """Insert or update the courses and sections of the file. The caller commits.

    The whole file is checked before the first write. Raises `CsvError` for the first bad row and
    `OSError` when the file cannot be read.
    """
    instructor_ids = get_instructor_ids(session)
    rows = read_csv(path, known_instructor_ids=instructor_ids.keys())
    return upsert_courses(
        session,
        [
            SectionImport(
                code=row.code,
                name_th=row.name_th,
                name_en=row.name_en,
                detail=row.detail,
                department=row.department,
                credits=row.credits,
                programmes=row.programmes,
                section_no=row.section_no,
                # The external_id stops here: courses only gets the user_id.
                instructor_id=instructor_ids[row.instructor_id] if row.instructor_id else None,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
            )
            for row in rows
        ],
    )
