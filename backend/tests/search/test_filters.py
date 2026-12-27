"""The `dept`, `day` and `time` filters, with total and paging (SCRUM-21 R3, design §3).

A filter matches when one of its values matches, and every filter sent must match. `day` and
`time` must hold for the same section, which lies inside one of the ranges sent.
"""

from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.search.params import SearchParams
from app.search.schemas import SearchResponse
from app.search.service import search_courses

MON, TUE, WED = 1, 2, 3
MORNING, AFTERNOON = "08:30-12:30", "12:30-16:30"


def search(db_session: Session, **query: Any) -> SearchResponse:
    return search_courses(db_session, SearchParams.model_validate(query), caller=None)


def codes(page: SearchResponse) -> list[str]:
    return [card.code for card in page.items]


def sections_of(page: SearchResponse) -> dict[str, list[str]]:
    """The matching sections of each course on the page, as `day start-end`."""
    return {
        card.code: [
            f"{section.day_of_week} {section.start_time:%H:%M}-{section.end_time:%H:%M}"
            for section in card.sections
        ]
        for card in page.items
    }


# No filter


def test_no_filter_finds_every_course_in_code_order(db_session, add_course) -> None:
    add_course("MTH300", sections=[(MON, "09:00", "12:00")])
    add_course("CPE100", department="CPE", sections=[(TUE, "13:00", "16:00")])
    add_course("MTH100")  # no section yet

    page = search(db_session)

    assert codes(page) == ["CPE100", "MTH100", "MTH300"]
    assert page.total == 3


def test_without_day_and_time_every_section_is_listed(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00"), (WED, "13:00", "16:00")])

    for query in ({}, {"dept": ["MTH"]}):
        assert sections_of(search(db_session, **query)) == {
            "MTH100": ["1 09:00-12:00", "3 13:00-16:00"]
        }


# dept


def test_dept_keeps_only_that_department(db_session, add_course) -> None:
    add_course("MTH100")
    add_course("CPE100", department="CPE")

    page = search(db_session, dept=["MTH"])

    assert codes(page) == ["MTH100"]
    assert page.total == 1


def test_several_depts_match_any_of_them(db_session, add_course) -> None:
    add_course("MTH100")
    add_course("CPE100", department="CPE")
    add_course("PHY100", department="PHY")

    assert codes(search(db_session, dept=["PHY", "MTH"])) == ["MTH100", "PHY100"]


def test_unknown_dept_matches_nothing_and_the_others_still_match(db_session, add_course) -> None:
    add_course("MTH100")

    assert search(db_session, dept=["NO-SUCH-DEPT"]).total == 0
    assert codes(search(db_session, dept=["NO-SUCH-DEPT", "MTH"])) == ["MTH100"]


def test_empty_dept_is_a_code_that_matches_nothing(db_session, add_course) -> None:
    # `?dept=` is a department code like any other, not "no filter" (review of #42).
    add_course("MTH100")

    page = search(db_session, dept=[""])

    assert page.items == []
    assert page.total == 0


# day


def test_day_keeps_courses_with_a_section_on_that_day(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00")])
    add_course("MTH200", sections=[(TUE, "09:00", "12:00")])
    add_course("MTH300")  # a course without sections never matches a day

    assert codes(search(db_session, day=[MON])) == ["MTH100"]


def test_several_days_match_any_of_them(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00")])
    add_course("MTH200", sections=[(TUE, "09:00", "12:00")])
    add_course("MTH300", sections=[(WED, "09:00", "12:00")])

    assert codes(search(db_session, day=[WED, MON])) == ["MTH100", "MTH300"]


def test_card_lists_only_the_sections_on_the_days_sent(db_session, add_course) -> None:
    add_course(
        "MTH100",
        sections=[(MON, "09:00", "12:00"), (TUE, "09:00", "12:00"), (WED, "13:00", "16:00")],
    )

    assert sections_of(search(db_session, day=[WED, MON])) == {
        "MTH100": ["1 09:00-12:00", "3 13:00-16:00"]
    }


# time


@pytest.mark.parametrize(
    ("start", "end"),
    [("08:30", "12:30"), ("09:00", "12:00"), ("08:30", "10:00"), ("11:00", "12:30")],
)
def test_section_inside_the_range_matches_its_ends_included(
    db_session, add_course, start, end
) -> None:
    add_course("MTH100", sections=[(MON, start, end)])

    assert codes(search(db_session, time=[MORNING])) == ["MTH100"]


@pytest.mark.parametrize(("start", "end"), [("08:00", "11:00"), ("11:00", "13:00")])
def test_section_partly_outside_the_range_does_not_match(
    db_session, add_course, start, end
) -> None:
    add_course("MTH100", sections=[(MON, start, end)])

    assert search(db_session, time=[MORNING]).total == 0


def test_section_crossing_two_ranges_matches_neither_but_matches_the_joined_one(
    db_session, add_course
) -> None:
    # The backend does not join ranges: the frontend sends 08:30-16:30 instead (Q8, T13).
    add_course("MTH100", sections=[(MON, "11:00", "14:00")])

    assert search(db_session, time=[MORNING, AFTERNOON]).total == 0
    assert codes(search(db_session, time=["08:30-16:30"])) == ["MTH100"]


def test_several_ranges_match_any_of_them(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00")])
    add_course("MTH200", sections=[(MON, "13:00", "16:00")])
    add_course("MTH300", sections=[(MON, "17:00", "20:00")])

    assert codes(search(db_session, time=[AFTERNOON, MORNING])) == ["MTH100", "MTH200"]


def test_any_valid_range_is_used_as_sent(db_session, add_course) -> None:
    # Not only the three presets: the student can change the start or the end (R17).
    add_course("MTH100", sections=[(MON, "08:00", "11:00")])

    assert search(db_session, time=[MORNING]).total == 0
    assert codes(search(db_session, time=["08:00-12:30"])) == ["MTH100"]


# day and time together


def test_day_and_time_must_hold_for_the_same_section(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00"), (WED, "14:00", "16:00")])

    assert search(db_session, day=[MON], time=["13:00-16:00"]).total == 0
    page = search(db_session, day=[WED], time=["13:00-16:00"])
    assert codes(page) == ["MTH100"]
    assert sections_of(page) == {"MTH100": ["3 14:00-16:00"]}


# Filters together


def test_every_filter_sent_must_match(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "12:00")])
    add_course("MTH200", sections=[(TUE, "09:00", "12:00")])
    add_course("CPE100", department="CPE", sections=[(MON, "09:00", "12:00")])

    assert codes(search(db_session, dept=["MTH"], day=[MON])) == ["MTH100"]
    assert codes(search(db_session, dept=["MTH", "CPE"], day=[MON], time=[MORNING])) == [
        "CPE100",
        "MTH100",
    ]


def test_course_with_two_matching_sections_counts_once(db_session, add_course) -> None:
    add_course("MTH100", sections=[(MON, "09:00", "10:30"), (MON, "10:30", "12:00")])
    add_course("MTH200", sections=[(MON, "09:00", "12:00")])

    page = search(db_session, day=[MON])

    assert codes(page) == ["MTH100", "MTH200"]
    assert page.total == 2
    assert sections_of(page)["MTH100"] == ["1 09:00-10:30", "1 10:30-12:00"]


# Paging


def test_pages_split_the_courses_without_skipping_or_repeating(db_session, add_course) -> None:
    every = [f"MTH{number}" for number in range(101, 108)]
    for code in reversed(every):
        add_course(code, sections=[(MON, "09:00", "12:00")])

    pages = [search(db_session, day=[MON], limit=3, offset=offset) for offset in (0, 3, 6)]

    assert [codes(page) for page in pages] == [every[0:3], every[3:6], every[6:7]]
    assert [page.total for page in pages] == [7, 7, 7]


def test_total_counts_every_page_and_an_offset_past_the_end_is_empty(
    db_session, add_course
) -> None:
    for number in range(101, 106):
        add_course(f"MTH{number}")
    add_course("CPE100", department="CPE")

    page = search(db_session, dept=["MTH"], limit=2)
    past_the_end = search(db_session, dept=["MTH"], limit=2, offset=10)

    assert (len(page.items), page.total) == (2, 5)
    assert (past_the_end.items, past_the_end.total) == ([], 5)


def test_default_page_is_the_first_20(db_session, add_course) -> None:
    for number in range(101, 126):
        add_course(f"MTH{number}")

    page = search(db_session)

    assert codes(page) == [f"MTH{number}" for number in range(101, 121)]
    assert page.total == 25
