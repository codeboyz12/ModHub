"""read_csv() of app/sync/csv_source.py (SCRUM-19 T3: R8, R14; design §3 and §5).

Every file is written to tmp_path. The instructor ids are invented.
"""

import csv
import io
from collections.abc import Callable
from datetime import time
from pathlib import Path

import pytest

from app.sync import CsvError, SectionRow, read_csv

COLUMNS = [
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
]
REQUIRED = [
    "code",
    "name_th",
    "department",
    "credits",
    "section_no",
    "day_of_week",
    "start_time",
    "end_time",
]
COURSE_COLUMNS = ["name_th", "name_en", "detail", "department", "credits", "programmes"]

SECRET_ID = "SECRET-ID-123"
SECRET_VALUES = [SECRET_ID, "วิชาลับเฉพาะ", "Secret Course Name", "รายละเอียดลับ"]
KNOWN = frozenset({SECRET_ID, "inst-02"})


def make_row(**overrides: str) -> dict[str, str]:
    row = {
        "code": "MTH101",
        "name_th": "วิชาลับเฉพาะ",
        "name_en": "Secret Course Name",
        "detail": "รายละเอียดลับ",
        "department": "MTH",
        "credits": "3",
        "programmes": "MTH",
        "section_no": "1",
        "instructor_id": SECRET_ID,
        "day_of_week": "1",
        "start_time": "09:00",
        "end_time": "12:00",
    }
    row.update(overrides)
    return row


def to_csv(rows: list[list[str]]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\r\n").writerows(rows)
    return out.getvalue()


def table(*rows: dict[str, str], header: list[str] = COLUMNS) -> str:
    return to_csv([header] + [[r.get(c, "") for c in header] for r in rows])


def write(tmp_path: Path, text: str, encoding: str = "utf-8") -> Path:
    path = tmp_path / "courses.csv"
    path.write_bytes(text.encode(encoding))
    return path


def read(path: Path, known: frozenset[str] = KNOWN) -> list[SectionRow]:
    return read_csv(path, known_instructor_ids=known)


def error_of(path: Path, known: frozenset[str] = KNOWN) -> CsvError:
    with pytest.raises(CsvError) as info:
        read(path, known)
    return info.value


def assert_no_value_leaks(error: CsvError) -> None:
    for value in SECRET_VALUES:
        assert value not in str(error)
        assert value not in error.reason


# --- valid files ---------------------------------------------------------------


def test_reads_a_valid_file(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        table(
            make_row(),
            make_row(
                section_no="2",
                instructor_id="",
                day_of_week="3",
                start_time="13:30",
                end_time="16:30",
            ),
        ),
    )

    first, second = read(path)

    assert first == SectionRow(
        row=2,
        code="MTH101",
        name_th="วิชาลับเฉพาะ",
        name_en="Secret Course Name",
        detail="รายละเอียดลับ",
        department="MTH",
        credits=3,
        programmes=frozenset({"MTH"}),
        section_no="1",
        instructor_id=SECRET_ID,
        day_of_week=1,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )
    assert second.row == 3
    assert second.section_no == "2"
    assert second.instructor_id is None
    assert (second.day_of_week, second.start_time, second.end_time) == (
        3,
        time(13, 30),
        time(16, 30),
    )


def test_accepts_a_byte_order_mark(tmp_path: Path) -> None:
    path = write(tmp_path, "\ufeff" + table(make_row()))
    assert [r.code for r in read(path)] == ["MTH101"]


def test_columns_may_come_in_any_order(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), header=list(reversed(COLUMNS))))
    assert read(path)[0].credits == 3


def test_optional_columns_may_be_empty(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(name_en="", detail=" ", programmes="", instructor_id="")))
    row = read(path)[0]
    assert (row.name_en, row.detail, row.programmes, row.instructor_id) == (
        None,
        None,
        frozenset(),
        None,
    )


def test_reads_programmes(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        table(
            make_row(programmes=" MTH ; CS;;MTH;"),
            make_row(code="MTH102", programmes=""),
        ),
    )
    open_to_two, open_to_all = read(path)
    assert open_to_two.programmes == frozenset({"MTH", "CS"})
    assert open_to_all.programmes == frozenset()


def test_normalises_text_columns(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(name_th="  กําลัง\u200b  สอง ", detail="ก\nข")))
    row = read(path)[0]
    assert row.name_th == "กำลัง สอง"
    assert row.detail == "ก\nข"


# --- detail keeps its line breaks ------------------------------------------------


def test_detail_keeps_line_breaks_and_normalises_each_line(tmp_path: Path) -> None:
    detail = "\n \u200b\n  บทที่\u200b 1   เวกเตอร์ \n\n\n\u200b \n  บทที่ 2 กําหนดค่า\n\n "
    path = write(tmp_path, table(make_row(detail=detail)))
    assert read(path)[0].detail == "บทที่ 1 เวกเตอร์\n\nบทที่ 2 กำหนดค่า"


@pytest.mark.parametrize("newline", ["\r\n", "\r", "\n"])
def test_detail_line_breaks_become_newline(tmp_path: Path, newline: str) -> None:
    path = write(tmp_path, table(make_row(detail=f"ก{newline}ข{newline}{newline}ค")))
    assert read(path)[0].detail == "ก\nข\n\nค"


@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x0b", "\x0c", "\x85"])
def test_other_line_separators_in_detail_become_spaces(tmp_path: Path, separator: str) -> None:
    path = write(tmp_path, table(make_row(detail=f"ก{separator}ข")))
    assert read(path)[0].detail == "ก ข"


def test_detail_of_only_blank_lines_is_empty(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(detail="\r\n \u200b\n\n\t")))
    assert read(path)[0].detail is None


def test_other_text_columns_stay_on_one_line(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(name_th="ก\nข", name_en="A\r\nB", code="MTH\n101")))
    row = read(path)[0]
    assert (row.name_th, row.name_en, row.code) == ("ก ข", "A B", "MTH 101")


def test_detail_line_breaks_count_when_rows_of_a_course_agree(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(detail="ก\nข"), make_row(section_no="2", detail="ก ข")))
    assert str(error_of(path)) == "row 3: detail differs from row 2"


def test_detail_newline_styles_agree(tmp_path: Path) -> None:
    path = write(
        tmp_path, table(make_row(detail="ก\r\nข"), make_row(section_no="2", detail="ก\nข "))
    )
    assert len(read(path)) == 2


# --- NUL characters ----------------------------------------------------------------


@pytest.mark.parametrize("column", COLUMNS)
def test_nul_in_any_column_is_an_error(tmp_path: Path, column: str) -> None:
    path = write(tmp_path, table(make_row(**{column: make_row()[column] + "\x00"})))
    error = error_of(path)
    assert str(error) == f"row 2: {column} contains a NUL character"
    assert_no_value_leaks(error)


@pytest.mark.parametrize("column", REQUIRED)
def test_nul_is_reported_before_the_rules_of_its_column(tmp_path: Path, column: str) -> None:
    path = write(tmp_path, table(make_row(**{column: "\x00"})))
    assert str(error_of(path)) == f"row 2: {column} contains a NUL character"


def test_nul_is_reported_before_the_rules_of_other_columns(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(code="", credits="x", detail="ก\x00")))
    assert str(error_of(path)) == "row 2: detail contains a NUL character"


def test_nul_in_instructor_id_is_reported_before_the_instructor_check(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(instructor_id=f"\x00{SECRET_ID}")))
    error = error_of(path, known=frozenset())
    assert str(error) == "row 2: instructor_id contains a NUL character"
    assert_no_value_leaks(error)


def test_first_column_with_nul_in_file_order_is_reported(tmp_path: Path) -> None:
    row = make_row(name_th="ก\x00", end_time="12:00\x00")
    assert str(error_of(write(tmp_path, table(row)))) == ("row 2: name_th contains a NUL character")
    reversed_file = table(row, header=list(reversed(COLUMNS)))
    assert str(error_of(write(tmp_path, reversed_file))) == (
        "row 2: end_time contains a NUL character"
    )


@pytest.mark.parametrize("credits", ["0", "32767"])
def test_credits_bounds_are_accepted(tmp_path: Path, credits: str) -> None:
    path = write(tmp_path, table(make_row(credits=credits)))
    assert read(path)[0].credits == int(credits)


def test_same_section_number_in_two_courses_is_fine(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), make_row(code="MTH102")))
    assert len(read(path)) == 2


def test_programmes_in_another_order_agree(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        table(make_row(programmes="MTH;CS"), make_row(section_no="2", programmes="CS; MTH")),
    )
    assert len(read(path)) == 2


def test_known_instructor_ids_is_required() -> None:
    with pytest.raises(TypeError):
        read_csv(Path("unused.csv"))  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        read_csv(Path("unused.csv"), KNOWN)  # type: ignore[misc]


def test_repr_hides_the_instructor_id(tmp_path: Path) -> None:
    row = read(write(tmp_path, table(make_row())))[0]
    assert row.instructor_id == SECRET_ID
    assert SECRET_ID not in repr(row)
    assert SECRET_ID not in str(row)


# --- instructor_id ---------------------------------------------------------------


def test_unknown_instructor_is_an_invalid_row(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), make_row(section_no="2", instructor_id="nobody")))
    error = error_of(path)
    assert (error.row, error.reason) == (3, "instructor_id is not a known instructor")


def test_unknown_instructor_message_hides_the_id(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row()))
    error = error_of(path, known=frozenset({"inst-02"}))
    assert str(error) == "row 2: instructor_id is not a known instructor"
    assert_no_value_leaks(error)


def test_instructor_id_is_trimmed(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(instructor_id=f"  {SECRET_ID} ")))
    assert read(path)[0].instructor_id == SECRET_ID


def test_instructor_id_is_not_normalised(tmp_path: Path) -> None:
    nfc, nfd = "caf\u00e9", "cafe\u0301"
    path = write(tmp_path, table(make_row(instructor_id=nfd)))
    assert error_of(path, known=frozenset({nfc})).reason == (
        "instructor_id is not a known instructor"
    )
    assert read(path, known=frozenset({nfd}))[0].instructor_id == nfd


# --- file and header -------------------------------------------------------------


def test_empty_file(tmp_path: Path) -> None:
    assert str(error_of(write(tmp_path, ""))) == "row 1: file is empty"


def test_file_of_only_blank_rows(tmp_path: Path) -> None:
    text = "\r\n" + "," * (len(COLUMNS) - 1) + "\r\n \t \r\n"
    assert str(error_of(write(tmp_path, text))) == "row 1: file is empty"


BLANK_ROWS = "\r\n" + "," * (len(COLUMNS) - 1) + "\r\n"  # rows 1 and 2


def test_blank_rows_before_the_header_are_skipped_but_counted(tmp_path: Path) -> None:
    path = write(tmp_path, BLANK_ROWS + table(make_row(), make_row(section_no="2")))
    assert [r.row for r in read(path)] == [4, 5]


def test_missing_column_uses_the_header_row(tmp_path: Path) -> None:
    path = write(tmp_path, BLANK_ROWS + table(make_row(), header=COLUMNS[:-1]))
    assert str(error_of(path)) == "row 3: missing column end_time"


def test_unknown_column_uses_the_header_row(tmp_path: Path) -> None:
    path = write(tmp_path, BLANK_ROWS + table(make_row(), header=COLUMNS + ["room"]))
    assert str(error_of(path)) == "row 3: unknown or duplicate column"


def test_no_data_rows_is_the_row_after_the_header(tmp_path: Path) -> None:
    path = write(tmp_path, BLANK_ROWS + table() + BLANK_ROWS)
    assert str(error_of(path)) == "row 4: no data rows"


def test_header_only(tmp_path: Path) -> None:
    assert str(error_of(write(tmp_path, table()))) == "row 2: no data rows"


def test_header_and_blank_rows_only(tmp_path: Path) -> None:
    text = table() + "\r\n" + "," * (len(COLUMNS) - 1) + "\r\n"
    assert str(error_of(write(tmp_path, text))) == "row 2: no data rows"


@pytest.mark.parametrize("column", COLUMNS)
def test_missing_column_is_named(tmp_path: Path, column: str) -> None:
    header = [c for c in COLUMNS if c != column]
    path = write(tmp_path, table(make_row(), header=header))
    assert str(error_of(path)) == f"row 1: missing column {column}"


def test_missing_column_is_reported_before_an_unknown_one(tmp_path: Path) -> None:
    header = [c for c in COLUMNS if c != "end_time"] + ["room"]
    path = write(tmp_path, table(make_row(), header=header))
    assert str(error_of(path)) == "row 1: missing column end_time"


def test_unknown_column_is_not_named(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), header=COLUMNS + [SECRET_ID]))
    error = error_of(path)
    assert str(error) == "row 1: unknown or duplicate column"
    assert_no_value_leaks(error)


def test_duplicate_column(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), header=COLUMNS + ["credits"]))
    assert str(error_of(path)) == "row 1: unknown or duplicate column"


def test_header_names_are_trimmed(tmp_path: Path) -> None:
    header = [f" {c} " for c in COLUMNS]
    path = write(tmp_path, to_csv([header, [make_row()[c] for c in COLUMNS]]))
    assert len(read(path)) == 1


def test_file_without_a_header_does_not_leak_its_first_row(tmp_path: Path) -> None:
    text = to_csv(
        [[make_row()[c] for c in COLUMNS], [make_row(section_no="2")[c] for c in COLUMNS]]
    )
    error = error_of(write(tmp_path, text))
    assert error.row == 1
    assert_no_value_leaks(error)


def test_tis620_file_reports_the_first_thai_row(tmp_path: Path) -> None:
    text = table(
        make_row(name_th="Plain", detail="", name_en="Plain"),
        make_row(code="MTH102", name_th="แคลคูลัส"),
    )
    error = error_of(write(tmp_path, text, encoding="cp874"))
    assert str(error) == "row 3: file is not UTF-8"


def test_header_that_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "courses.csv"
    path.write_bytes(b"\xa1" + table(make_row()).encode())
    assert str(error_of(path)) == "row 1: file is not UTF-8"


def test_csv_error_becomes_csv_error_with_row_number(tmp_path: Path) -> None:
    text = table(make_row(), make_row(section_no="2", detail="x" * 131073))
    error = error_of(write(tmp_path, text))
    assert str(error) == "row 3: row cannot be read as CSV"
    assert error.__cause__ is None
    assert error.__suppress_context__ is True


# --- rows ------------------------------------------------------------------------


@pytest.mark.parametrize("change", [lambda cells: cells[:-1], lambda cells: cells + ["x"]])
def test_wrong_number_of_values(tmp_path: Path, change: Callable[[list[str]], list[str]]) -> None:
    good = [make_row()[c] for c in COLUMNS]
    bad = change([make_row(section_no="2")[c] for c in COLUMNS])
    error = error_of(write(tmp_path, to_csv([COLUMNS, good, bad])))
    assert str(error) == "row 3: wrong number of values"


@pytest.mark.parametrize("column", REQUIRED)
@pytest.mark.parametrize("value", ["", "   ", "\u200b \u00a0"])
def test_required_column_empty_after_normalising(tmp_path: Path, column: str, value: str) -> None:
    path = write(tmp_path, table(make_row(**{column: value})))
    assert str(error_of(path)) == f"row 2: {column} is required"


@pytest.mark.parametrize("credits", ["-1", "32768", "1.5", "3 credits", "๓", "³", "+3", "0x3"])
def test_bad_credits(tmp_path: Path, credits: str) -> None:
    error = error_of(write(tmp_path, table(make_row(credits=credits))))
    assert str(error) == "row 2: credits must be a whole number from 0 to 32767"


@pytest.mark.parametrize("day", ["0", "8", "๓", "³", "1.0", "Mon"])
def test_bad_day_of_week(tmp_path: Path, day: str) -> None:
    error = error_of(write(tmp_path, table(make_row(day_of_week=day))))
    assert str(error) == "row 2: day_of_week must be a whole number from 1 to 7"


@pytest.mark.parametrize("column", ["start_time", "end_time"])
@pytest.mark.parametrize("value", ["9:00", "24:00", "12:60", "09:00:00", "๐๙:๐๐", "noon"])
def test_bad_time(tmp_path: Path, column: str, value: str) -> None:
    other = {"start_time": "00:00"} if column == "end_time" else {"end_time": "23:59"}
    error = error_of(write(tmp_path, table(make_row(**{column: value}, **other))))
    assert str(error) == f"row 2: {column} must be HH:MM"


@pytest.mark.parametrize("end", ["09:00", "08:59"])
def test_end_must_be_after_start(tmp_path: Path, end: str) -> None:
    error = error_of(write(tmp_path, table(make_row(start_time="09:00", end_time=end))))
    assert str(error) == "row 2: end_time must be after start_time"


@pytest.mark.parametrize("column", COURSE_COLUMNS)
def test_rows_of_a_course_must_agree(tmp_path: Path, column: str) -> None:
    other = {"credits": "4", "programmes": "CS"}.get(column, "อื่น")
    path = write(tmp_path, table(make_row(), make_row(section_no="2", **{column: other})))
    error = error_of(path)
    assert str(error) == f"row 3: {column} differs from row 2"
    assert_no_value_leaks(error)


def test_rows_that_differ_only_in_spacing_agree(tmp_path: Path) -> None:
    path = write(
        tmp_path, table(make_row(), make_row(section_no="2", name_th=" วิชาลับเฉพาะ\u200b "))
    )
    assert len(read(path)) == 2


def test_duplicate_section(tmp_path: Path) -> None:
    path = write(tmp_path, table(make_row(), make_row(code="MTH102"), make_row()))
    assert str(error_of(path)) == "row 4: duplicate section, first seen at row 2"


def test_row_numbers_count_csv_rows_not_lines(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        table(
            make_row(detail="บรรทัดหนึ่ง\nบรรทัดสอง\nบรรทัดสาม"),
            make_row(section_no="2", detail="บรรทัดหนึ่ง บรรทัดสอง บรรทัดสาม", credits="x"),
        ),
    )
    assert str(error_of(path)) == "row 3: credits must be a whole number from 0 to 32767"


def test_blank_rows_are_skipped_but_counted(tmp_path: Path) -> None:
    lines = table(make_row()).split("\r\n")[:2]
    text = "\r\n".join(lines) + "\r\n\r\n" + "," * (len(COLUMNS) - 1) + "\r\n"
    text += to_csv([[make_row(section_no="2", day_of_week="9")[c] for c in COLUMNS]])
    assert str(error_of(write(tmp_path, text))) == (
        "row 5: day_of_week must be a whole number from 1 to 7"
    )


def test_valid_rows_after_blank_rows_keep_their_row_number(tmp_path: Path) -> None:
    text = to_csv([COLUMNS]) + "\r\n" + to_csv([[make_row()[c] for c in COLUMNS]])
    assert read(write(tmp_path, text))[0].row == 3


def test_unclosed_quote_is_an_error(tmp_path: Path) -> None:
    def line(detail: str, section_no: str) -> str:
        cells = [make_row(section_no=section_no)[c] for c in COLUMNS]
        cells[COLUMNS.index("detail")] = detail
        return ",".join(cells)

    text = (
        ",".join(COLUMNS)
        + "\r\n"
        + line('"unclosed detail', "1")
        + "\r\n"
        + line('"normal detail"', "2")
        + "\r\n"
    )
    assert str(error_of(write(tmp_path, text))) == "row 2: row cannot be read as CSV"


def test_reads_escaped_quotes(tmp_path: Path) -> None:
    cells = [make_row()[c] for c in COLUMNS]
    cells[COLUMNS.index("detail")] = '"say ""hi"""'
    text = ",".join(COLUMNS) + "\r\n" + ",".join(cells) + "\r\n"
    assert read(write(tmp_path, text))[0].detail == 'say "hi"'


@pytest.mark.parametrize("later_problem", ["too long", "not utf-8"])
def test_first_bad_row_wins(tmp_path: Path, later_problem: str) -> None:
    bad_credits = table(make_row(credits="x")).encode()
    if later_problem == "too long":
        later = table(make_row(section_no="2", detail="x" * 131073)).split("\r\n", 1)[1].encode()
    else:
        later = (
            b"MTH102,\xa1\xa2," + b",".join(make_row()[c].encode() for c in COLUMNS[2:]) + b"\r\n"
        )
    path = tmp_path / "courses.csv"
    path.write_bytes(bad_credits + later)
    assert str(error_of(path)) == "row 2: credits must be a whole number from 0 to 32767"


BAD_FILES: dict[str, Callable[[], str]] = {
    "missing column": lambda: table(make_row(), header=COLUMNS[:-1]),
    "unknown column": lambda: table(make_row(), header=COLUMNS + [SECRET_ID]),
    "no header": lambda: to_csv([[make_row()[c] for c in COLUMNS]]),
    "wrong count": lambda: to_csv([COLUMNS, [make_row()[c] for c in COLUMNS] + [SECRET_ID]]),
    "required": lambda: table(make_row(code="")),
    "credits": lambda: table(make_row(credits=SECRET_ID)),
    "day": lambda: table(make_row(day_of_week=SECRET_ID)),
    "time": lambda: table(make_row(start_time=SECRET_ID)),
    "end before start": lambda: table(make_row(start_time="12:00", end_time="09:00")),
    "unknown instructor": lambda: table(make_row(instructor_id="x"), make_row(section_no="2")),
    "disagree": lambda: table(make_row(), make_row(section_no="2", name_th=SECRET_ID)),
    "duplicate": lambda: table(make_row(), make_row()),
    "too long": lambda: table(make_row(detail=SECRET_ID * 20000)),
    "nul": lambda: table(make_row(name_th="วิชาลับเฉพาะ\x00")),
    "nul in instructor_id": lambda: table(make_row(instructor_id=SECRET_ID + "\x00")),
}


@pytest.mark.parametrize("name", list(BAD_FILES))
def test_error_messages_never_contain_file_values(tmp_path: Path, name: str) -> None:
    error = error_of(write(tmp_path, BAD_FILES[name]()), known=frozenset({SECRET_ID}))
    assert_no_value_leaks(error)


def test_unknown_instructor_message_never_contains_the_id(tmp_path: Path) -> None:
    error = error_of(write(tmp_path, table(make_row())), known=frozenset())
    assert_no_value_leaks(error)
