"""Read and check the course CSV file (SCRUM-19 T3: R8, R14; design §3 and §5).

`read_csv` touches no database. It returns every row once the whole file is valid, or raises
`CsvError` for the first bad row. Rows are read and checked one at a time, so a problem further
down the file never hides an earlier one.

Row numbers are CSV rows as a spreadsheet shows them: a quoted value over several lines is one
row, and a blank row is skipped but still counted, before the header too. The header is the first
row that is not blank.

A NUL character in any value is reported before any other rule of the row. Every value goes
through `thai_text.normalize`, except `instructor_id`, which is only trimmed, and `detail`, which
keeps its line breaks.

Error messages name the column, never a value from the file: an unknown header can be a data
row of a file without a header, and `instructor_id` must never be printed (design §6).
"""

import csv
import io
import re
from collections.abc import Iterator
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path

from app.shared.thai_text import normalize

COLUMNS = (
    "code",
    "name_th",
    "name_en",
    "detail",
    "department",
    "credits",
    "programmes",
    "section_no",
    "instructor_id",
    "day_of_week",
    "start_time",
    "end_time",
)
REQUIRED = (
    "code",
    "name_th",
    "department",
    "credits",
    "section_no",
    "day_of_week",
    "start_time",
    "end_time",
)
# Columns of the course, repeated on each of its rows: every row of a course must agree.
COURSE_COLUMNS = ("name_th", "name_en", "detail", "department", "credits", "programmes")
MAX_CREDITS = 32767  # smallint in docs/erd.md; the contract sets minimum 0

# [0-9] and not \d or str.isdigit(): those accept Thai digits and superscripts.
_WHOLE_NUMBER = re.compile("[0-9]{1,5}")
_TIME = re.compile("([01][0-9]|2[0-3]):([0-5][0-9])")
_LINE_BREAK = re.compile("\r\n|\r|\n")
# Bytes that are not UTF-8 decode to these with errors="surrogateescape".
_NOT_UTF8 = re.compile("[\udc80-\udcff]")


@dataclass(frozen=True)
class SectionRow:
    """One clean row: a section and the columns of its course."""

    row: int
    code: str
    name_th: str
    name_en: str | None
    detail: str | None
    department: str
    credits: int
    programmes: frozenset[str]  # empty: open to every programme (R14)
    section_no: str
    instructor_id: str | None = field(repr=False)  # users.external_id, never printed
    day_of_week: int
    start_time: time
    end_time: time


class CsvError(Exception):
    """The first bad row of the file and why. Nothing should be written."""

    def __init__(self, row: int, reason: str) -> None:
        super().__init__(f"row {row}: {reason}")
        self.row = row
        self.reason = reason


def read_csv(path: Path, *, known_instructor_ids: AbstractSet[str]) -> list[SectionRow]:
    """Read and check `path`. A non-empty `instructor_id` must be in `known_instructor_ids`.

    `known_instructor_ids` has no default, so a caller cannot skip that check by forgetting it.
    """
    text = path.read_bytes().decode("utf-8-sig", errors="surrogateescape")
    records = _records(text)

    first = next(records, None)
    if first is None:
        raise CsvError(1, "file is empty")
    header_row, header_cells = first
    header = [name.strip() for name in header_cells]
    for column in COLUMNS:
        if column not in header:
            raise CsvError(header_row, f"missing column {column}")
    if len(header) != len(COLUMNS):
        raise CsvError(header_row, "unknown or duplicate column")

    rows: list[SectionRow] = []
    courses: dict[str, SectionRow] = {}
    sections: dict[tuple[str, str], int] = {}
    for row, cells in records:
        if len(cells) != len(header):
            raise CsvError(row, "wrong number of values")
        values = dict(zip(header, cells, strict=True))
        for column, value in values.items():
            if "\x00" in value:
                raise CsvError(row, f"{column} contains a NUL character")
        section = _parse(row, values, known_instructor_ids)

        course = courses.setdefault(section.code, section)
        for column in COURSE_COLUMNS:
            if getattr(section, column) != getattr(course, column):
                raise CsvError(row, f"{column} differs from row {course.row}")

        first_seen = sections.setdefault((section.code, section.section_no), row)
        if first_seen != row:
            raise CsvError(row, f"duplicate section, first seen at row {first_seen}")
        rows.append(section)

    if not rows:
        raise CsvError(header_row + 1, "no data rows")
    return rows


def _records(text: str) -> Iterator[tuple[int, list[str]]]:
    """Yield (row number, cells) one CSV row at a time, skipping blank rows but counting them."""
    # strict: an unclosed quote is an error, not two rows silently joined into one.
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    row = 0
    while True:
        try:
            cells = next(reader)
        except StopIteration:
            return
        except csv.Error:
            # The csv message can quote the file, so it is dropped.
            raise CsvError(row + 1, "row cannot be read as CSV") from None
        row += 1
        if any(_NOT_UTF8.search(cell) for cell in cells):
            raise CsvError(row, "file is not UTF-8")
        if any(cell.strip() for cell in cells):
            yield row, cells


def _parse(row: int, values: dict[str, str], known_instructor_ids: AbstractSet[str]) -> SectionRow:
    # instructor_id must match users.external_id exactly, so it is only trimmed.
    text = {column: normalize(value) for column, value in values.items()}
    text["detail"] = _normalize_detail(values["detail"])
    instructor_id = values["instructor_id"].strip() or None

    for column in REQUIRED:
        if not text[column]:
            raise CsvError(row, f"{column} is required")

    credits = _whole_number(text["credits"], 0, MAX_CREDITS)
    if credits is None:
        raise CsvError(row, f"credits must be a whole number from 0 to {MAX_CREDITS}")
    day_of_week = _whole_number(text["day_of_week"], 1, 7)
    if day_of_week is None:
        raise CsvError(row, "day_of_week must be a whole number from 1 to 7")
    start_time = _time(text["start_time"])
    if start_time is None:
        raise CsvError(row, "start_time must be HH:MM")
    end_time = _time(text["end_time"])
    if end_time is None:
        raise CsvError(row, "end_time must be HH:MM")
    if end_time <= start_time:
        raise CsvError(row, "end_time must be after start_time")
    if instructor_id is not None and instructor_id not in known_instructor_ids:
        raise CsvError(row, "instructor_id is not a known instructor")

    return SectionRow(
        row=row,
        code=text["code"],
        name_th=text["name_th"],
        name_en=text["name_en"] or None,
        detail=text["detail"] or None,
        department=text["department"],
        credits=credits,
        programmes=frozenset(code.strip() for code in text["programmes"].split(";")) - {""},
        section_no=text["section_no"],
        instructor_id=instructor_id,
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time,
    )


def _normalize_detail(value: str) -> str:
    """Normalise each line and keep the line breaks as \\n, with no run of blank lines.

    Only \\r\\n, \\r and \\n break a line: other separators such as U+2028 become spaces.
    """
    lines: list[str] = []
    for line in _LINE_BREAK.split(value):
        line = normalize(line)
        if line or (lines and lines[-1]):
            lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _whole_number(value: str, low: int, high: int) -> int | None:
    if not _WHOLE_NUMBER.fullmatch(value):
        return None
    number = int(value)
    return number if low <= number <= high else None


def _time(value: str) -> time | None:
    match = _TIME.fullmatch(value)
    return time(int(match[1]), int(match[2])) if match else None
