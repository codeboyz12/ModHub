"""The search indexes and the response time of GET /api/courses/search (SCRUM-21 R13).

Design §4: with 30 courses PostgreSQL may still read whole tables, so these tests check that the
indexes exist and that the endpoint is fast enough on the seeded data, not that the planner picks
the indexes.
"""

import time

from sqlalchemy import text
from sqlalchemy.orm import Session

from app import seed
from app.auth import seed_demo_people, seed_test_accounts
from app.sync import import_csv

SEARCH = "/api/courses/search"

# index name → the part of its definition after the table name
EXPECTED_INDEXES = {
    "ix_courses_department": "USING btree (department)",
    "ix_sections_day_of_week_start_time": "USING btree (day_of_week, start_time)",
    "ix_sections_instructor_id": "USING btree (instructor_id)",
    "ix_courses_code_trgm": "USING gin (code gin_trgm_ops)",
    "ix_courses_name_th_trgm": "USING gin (name_th gin_trgm_ops)",
    "ix_courses_name_en_trgm": "USING gin (name_en gin_trgm_ops)",
    "ix_users_name_trgm": "USING gin (name gin_trgm_ops)",
}

# What a student does on the search page: words, an instructor's name, filters, and paging.
SEARCHES = [
    {},
    {"q": "พีชคณิต"},
    {"q": "MTH3"},
    {"q": "analysis"},
    {"q": "สมชาย"},
    {"q": "สถิติ ประยุกต์"},
    {"dept": "MTH", "day": [1, 3]},
    {"time": "08:30-12:30"},
    {"q": "การ", "day": [2, 4], "time": ["12:30-16:30", "16:30-23:59"]},
    {"offset": 20},
]


def test_search_indexes_exist(db_session: Session) -> None:
    rows = db_session.execute(
        text("SELECT indexname, indexdef FROM pg_indexes WHERE indexname = ANY(:names)"),
        {"names": list(EXPECTED_INDEXES)},
    )
    definitions = {name: definition for name, definition in rows}

    assert set(definitions) == set(EXPECTED_INDEXES)
    for name, expected in EXPECTED_INDEXES.items():
        assert definitions[name].endswith(expected), definitions[name]


def test_p95_of_100_searches_is_under_300_ms(api, db_session: Session) -> None:
    seed_test_accounts(db_session)
    seed_demo_people(db_session)
    import_csv(db_session, seed.COURSES_FILE)
    # The first request also starts the app; only the searches after it count.
    assert api.get(SEARCH).status_code == 200

    seconds = []
    for number in range(100):
        params = SEARCHES[number % len(SEARCHES)]
        start = time.perf_counter()
        response = api.get(SEARCH, params=params)
        seconds.append(time.perf_counter() - start)
        assert response.status_code == 200, params

    p95 = sorted(seconds)[94]
    assert p95 < 0.300, f"p95 {p95 * 1000:.0f} ms, slowest {max(seconds) * 1000:.0f} ms"
