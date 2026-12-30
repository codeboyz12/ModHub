"""SCRUM-21: ค้นหาวิชาด้วยคำค้นหรือชื่ออาจารย์ และกรองตามหมวด วัน เวลา

AC1, AC3 and AC5 through the API, on the 30 demo courses. The search page (AC1, AC2) and the
choice of the embedding model (AC4) are checked by hand, in the pull request.
"""

import pytest

SEARCH = "/api/courses/search"


@pytest.fixture
def browser(demo_data, app, auth_client):
    """A visitor's browser. It keeps the cookie after `log_in`."""
    with auth_client(app) as client:
        yield client


def log_in(browser, account):
    response = browser.post("/api/auth/mock/login", json={"account_id": account})
    assert response.status_code == 200


def search(browser, **params):
    """The codes of every course found, in order of code."""
    response = browser.get(SEARCH, params={"limit": 50, **params})
    assert response.status_code == 200
    return sorted(course["code"] for course in response.json()["items"])


# AC1: มีช่องค้นหาและตัวกรอง department / day / time


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        pytest.param({"q": "MTH342"}, ["MTH342"], id="code"),
        pytest.param({"q": "ทฤษฎี"}, ["MTH311", "MTH342", "MTH348", "MTH412"], id="Thai name"),
        pytest.param({"q": "GRAPH theory"}, ["MTH342"], id="English name, any case"),
        pytest.param(
            {"q": "วิภา"}, ["MTH211", "MTH314", "MTH321", "MTH421", "MTH425"], id="instructor"
        ),
        pytest.param({"q": "ไม่มีวิชานี้"}, [], id="nothing found"),
        pytest.param(
            {"day": 6}, ["MTH311", "MTH328", "MTH348", "MTH412", "MTH442", "MTH446"], id="Saturday"
        ),
        pytest.param(
            {"day": 6, "time": "08:30-12:30"}, ["MTH328", "MTH442", "MTH446"], id="day and time"
        ),
        pytest.param({"q": "วิภา", "day": 3}, ["MTH211", "MTH421"], id="instructor and day"),
        pytest.param({"dept": "MTH", "q": "MTH342"}, ["MTH342"], id="department"),
        pytest.param({"dept": "PHY", "q": "MTH342"}, [], id="other department"),
    ],
)
def test_ac1_search_and_filters(browser, params, expected):
    assert search(browser, **params) == expected


# AC3: Validate query params ได้


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("q", "ก" * 301, id="q too long"),
        pytest.param("day", "8", id="day 8"),
        pytest.param("day", "monday", id="day is a word"),
        pytest.param("time", "morning", id="time is a word"),
        pytest.param("time", "25:00-26:00", id="no such time"),
        pytest.param("mode", "magic", id="unknown mode"),
    ],
)
def test_ac3_wrong_value_is_refused_and_named(browser, name, value):
    response = browser.get(SEARCH, params={name: value})

    assert response.status_code == 400
    assert [problem["name"] for problem in response.json()["invalid_params"]] == [name]


def test_ac3_longest_allowed_keyword_is_accepted(browser):
    assert search(browser, q="ก" * 300) == []


# AC5: นักศึกษาที่ login ค้นเจอเฉพาะวิชาที่สาขาตัวเองลงได้ คนอื่นเห็นทุกวิชา


@pytest.mark.parametrize(
    ("account", "total"),
    [
        pytest.param("student1", 24, id="MTH student"),
        pytest.param("student2", 22, id="CS student"),
        pytest.param("instructor1", 30, id="instructor"),
        pytest.param("admin1", 30, id="admin"),
    ],
)
def test_ac5_number_of_courses_for_each_account(browser, account, total):
    assert len(search(browser)) == 30  # before login: a visitor sees every course

    log_in(browser, account)

    assert len(search(browser)) == total


def test_ac5_student_does_not_find_a_course_of_another_programme(browser):
    # MTH252 is open to CS only, MTH314 to MTH only, MTH232 to everyone.
    log_in(browser, "student1")
    assert search(browser, q="MTH252") == []
    assert search(browser, q="MTH314") == ["MTH314"]
    assert search(browser, q="MTH232") == ["MTH232"]
