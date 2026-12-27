"""Keyword matching and ranking (SCRUM-21 R2, R4, design §3).

`q` is normalised, then split on spaces; every word must be found in the code, the Thai or
English name, or the name of an instructor of the course, in any case. Ranking looks at the
whole `q`: exact code, then a code or name that starts with it, then one that contains it, then
every other match; ties go in `code` order. Every name here is invented.
"""

from datetime import time
from typing import Any

from sqlalchemy import Engine, event
from sqlalchemy.orm import Session

from app.courses import Section
from app.search.params import SearchParams
from app.search.schemas import SearchResponse
from app.search.service import search_courses

MON, WED = 1, 3
MORNING = "08:30-12:30"
# One Monday-morning section, for courses that need an instructor.
ONE_SECTION = [(MON, "09:00", "12:00")]


def search(db_session: Session, **query: Any) -> SearchResponse:
    return search_courses(db_session, SearchParams.model_validate(query), caller=None)


def codes(page: SearchResponse) -> list[str]:
    return [card.code for card in page.items]


# Fields (R2)


def test_code_matches_part_of_it_in_any_case(db_session, add_course) -> None:
    add_course("MTH231")
    add_course("CPE231", department="CPE")

    assert codes(search(db_session, q="mth2")) == ["MTH231"]


def test_thai_name_matches_part_of_a_word(db_session, add_course) -> None:
    # Thai has no spaces between words, so a substring is found inside a word.
    add_course("MTH300", name_th="แคลคูลัสขั้นสูง")
    add_course("MTH301", name_th="พีชคณิตเชิงเส้น")

    assert codes(search(db_session, q="คูลัส")) == ["MTH300"]


def test_english_name_matches_in_any_case(db_session, add_course) -> None:
    add_course("MTH310", name_en="Linear Algebra")
    add_course("MTH311", name_en="Number Theory")
    add_course("MTH312")  # no English name

    assert codes(search(db_session, q="ALGEBRA")) == ["MTH310"]
    assert codes(search(db_session, q="linear alg")) == ["MTH310"]


def test_instructor_name_matches(db_session, add_course, add_instructor) -> None:
    somchai = add_instructor("สมชาย ใจดี")
    other = add_instructor("วิภา ทดสอบ")
    add_course("MTH320", sections=ONE_SECTION, instructor=somchai)
    add_course("MTH321", sections=ONE_SECTION, instructor=other)
    add_course("MTH322")  # no section, so no instructor

    assert codes(search(db_session, q="สมชาย")) == ["MTH320"]


def test_description_is_not_searched(db_session, add_course) -> None:
    course = add_course("MTH330")
    course.detail = "เนื้อหาเกี่ยวกับทฤษฎีกราฟ"
    db_session.flush()

    assert search(db_session, q="กราฟ").total == 0


def test_every_word_must_match_some_field(db_session, add_course, add_instructor) -> None:
    somchai = add_instructor("สมชาย ใจดี")
    other = add_instructor("วิภา ทดสอบ")
    add_course("MTH340", sections=ONE_SECTION, name_th="คณิตศาสตร์ประยุกต์", instructor=somchai)
    add_course("MTH341", sections=ONE_SECTION, name_th="คณิตศาสตร์ไม่ต่อเนื่อง", instructor=other)
    add_course("MTH342", sections=ONE_SECTION, name_th="สถิติ", instructor=somchai)

    # One word in the name, the other in the instructor name.
    assert codes(search(db_session, q="คณิต สมชาย")) == ["MTH340"]


def test_no_match_gives_an_empty_page(db_session, add_course) -> None:
    add_course("MTH350")

    page = search(db_session, q="ไม่มีวิชานี้")

    assert page.items == []
    assert page.total == 0


# Thai-aware (R2): q is normalised like the imported course text


def test_split_sara_am_and_zero_width_characters_still_match(db_session, add_course) -> None:
    add_course("MTH360", name_th="การจำลองสถานการณ์")  # จำ with SARA AM (U+0E33)
    add_course("MTH359", name_th="สถิติ")

    # NIKHAHIT + SARA AA typed instead of SARA AM, and a zero-width space inside the word.
    assert codes(search(db_session, q="จ\u0e4d\u0e32ลอง")) == ["MTH360"]
    assert codes(search(db_session, q="การ\u200bจำ")) == ["MTH360"]


def test_several_spaces_between_words_count_as_one(db_session, add_course) -> None:
    add_course("MTH361", name_en="Linear Algebra")
    add_course("MTH360", name_en="Statistics")

    assert codes(search(db_session, q="linear \u3000  algebra")) == ["MTH361"]


def test_q_of_only_zero_width_characters_searches_for_nothing(db_session, add_course) -> None:
    # It normalises to an empty keyword, so it is no keyword at all, as if `q` were not sent.
    add_course("MTH362")
    add_course("MTH363")

    assert codes(search(db_session, q="\u200b\u200b")) == ["MTH362", "MTH363"]


# Wildcards (design §3): %, _ and \ are ordinary characters


def test_percent_is_an_ordinary_character(db_session, add_course) -> None:
    add_course("MTH370", name_en="100% Proof")
    add_course("MTH371", name_en="1000 Problems")

    assert codes(search(db_session, q="100%")) == ["MTH370"]


def test_underscore_is_an_ordinary_character(db_session, add_course) -> None:
    add_course("MTH372", name_en="Lab_A")
    add_course("MTH373", name_en="LabXA")

    assert codes(search(db_session, q="b_a")) == ["MTH372"]


def test_backslash_and_slash_are_ordinary_characters(db_session, add_course) -> None:
    add_course("MTH374", name_en="Sets \\ Logic")
    add_course("MTH375", name_en="Probability/Statistics")
    add_course("MTH376", name_en="Plain Name")

    assert codes(search(db_session, q="\\")) == ["MTH374"]
    assert codes(search(db_session, q="/")) == ["MTH375"]


# Ranking (Q7)


def test_exact_code_then_prefix_then_substring(db_session, add_course) -> None:
    # The AAA codes sort first, so only the rank can put MTH101 in front of them.
    add_course("AAA002", name_th="ต่อยอดจาก MTH101")  # a name contains it
    add_course("AAA001", name_en="MTH101 Workshop")  # a name starts with it
    add_course("MTH1010")  # the code starts with it
    add_course("MTH101")  # the exact code, in another case below

    assert codes(search(db_session, q="mth101")) == ["MTH101", "AAA001", "MTH1010", "AAA002"]


def test_a_name_match_comes_before_an_instructor_match(
    db_session, add_course, add_instructor
) -> None:
    somchai = add_instructor("สมชาย ใจดี")
    add_course("AAA100", sections=ONE_SECTION, instructor=somchai)  # every other match
    add_course("ZZZ100", name_th="สัมมนากับสมชาย")  # the name contains it

    assert codes(search(db_session, q="สมชาย")) == ["ZZZ100", "AAA100"]


def test_ranking_looks_at_the_whole_query(db_session, add_course, add_instructor) -> None:
    somchai = add_instructor("สมชาย ใจดี")
    # Each word is found, but no single field holds the whole query: every other match.
    add_course("MTH381", sections=ONE_SECTION, name_th="คณิตศาสตร์", instructor=somchai)
    # The whole query is in the name.
    add_course("MTH382", name_th="สัมมนา คณิต สมชาย")

    assert codes(search(db_session, q="คณิต สมชาย")) == ["MTH382", "MTH381"]


def test_ties_go_in_code_order_and_paging_is_stable(db_session, add_course) -> None:
    for code in ("MTH393", "MTH391", "MTH394", "MTH392"):
        add_course(code)  # every Thai name starts with "วิชา"
    add_course("MTH390", name_th="สถิติ")  # no match

    first = search(db_session, q="วิชา", limit=2)
    second = search(db_session, q="วิชา", limit=2, offset=2)

    assert codes(first) == ["MTH391", "MTH392"]
    assert codes(second) == ["MTH393", "MTH394"]
    assert first.total == second.total == 4


def statements_of(engine: Engine, db_session: Session, q: str) -> tuple[list[str], list[str]]:
    """The codes found for `q` and the SQL statements the search sent."""
    statements: list[str] = []

    def record(_connection, _cursor, statement, *_args) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        found = codes(search(db_session, q=q))
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return found, statements


def test_a_repeated_word_counts_once(db_session, migrated_engine, add_course) -> None:
    # One condition per distinct word: repeating a word cannot make the query bigger.
    add_course("MTH231", name_th="พีชคณิตเชิงเส้น")
    add_course("MTH300", name_th="สถิติ")

    once = statements_of(migrated_engine, db_session, "พีชคณิต")
    repeated = statements_of(migrated_engine, db_session, "พีชคณิต พีชคณิต พีชคณิต")

    assert once[0] == ["MTH231"]
    assert repeated == once


# Keyword with filters (R4)


def test_keyword_and_filters_together(db_session, add_course) -> None:
    add_course("MTH400", sections=[(MON, "09:00", "12:00"), (WED, "13:00", "16:00")])
    add_course("MTH401", sections=[(WED, "09:00", "12:00")])  # wrong day
    add_course("CPE400", department="CPE", sections=[(MON, "09:00", "12:00")])  # wrong dept
    add_course("MTH500", sections=[(MON, "09:00", "12:00")], name_th="สถิติ")  # no keyword

    page = search(db_session, q="mth4", dept=["MTH"], day=[MON], time=[MORNING])

    assert codes(page) == ["MTH400"]
    assert page.total == 1
    # The card still lists only the sections that match the filters.
    [card] = page.items
    assert [(s.day_of_week, f"{s.start_time:%H:%M}") for s in card.sections] == [(MON, "09:00")]


def test_instructor_must_teach_a_section_that_matches_the_filters(
    db_session, add_course, add_instructor
) -> None:
    # PO decision 2026-12-26 (#52): the card must list a section of the instructor searched for.
    somchai = add_instructor("สมชาย ใจดี")
    other = add_instructor("วิภา ทดสอบ")
    add_course("MTH410", sections=[(MON, "09:00", "12:00")], instructor=somchai)
    shared = add_course("MTH411", sections=[(WED, "09:00", "12:00")], instructor=somchai)
    # Another instructor teaches the Monday section of MTH411.
    db_session.add(
        Section(
            course_id=shared.course_id,
            section_no="2",
            day_of_week=MON,
            start_time=time(9),
            end_time=time(12),
            instructor_id=other.user_id,
        )
    )
    db_session.flush()

    assert codes(search(db_session, q="สมชาย", day=[MON])) == ["MTH410"]
    # Without a day or time filter, any section counts.
    assert codes(search(db_session, q="สมชาย")) == ["MTH410", "MTH411"]


def test_total_counts_every_match_with_a_keyword(db_session, add_course) -> None:
    for number in range(5):
        add_course(f"MTH6{number:02d}")
    add_course("CPE600", department="CPE", name_th="อื่น ๆ")

    page = search(db_session, q="mth6", limit=2, offset=2)

    assert codes(page) == ["MTH602", "MTH603"]
    assert page.total == 5
