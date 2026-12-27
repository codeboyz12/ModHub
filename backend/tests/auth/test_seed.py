"""The seed command and its accounts (SCRUM-16 R2, R15; design §4).

The demo courses are in tests/test_seed.py.
"""

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from sqlalchemy import create_engine, func, pool, select, update
from sqlalchemy.orm import Session

from app.auth import User, seed_demo_people, seed_test_accounts
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[2]
TEST_IDS = ("student1", "student2", "instructor1", "admin1")
DEMO_IDS = (
    *(f"instructor{n}" for n in range(2, 11)),
    *(f"student{n}" for n in range(3, 11)),
)


def all_users(session: Session) -> list[tuple]:
    """Every column of every user, so a test can compare the whole table."""
    return [tuple(row) for row in session.execute(select(User.__table__).order_by(User.user_id))]


def test_seeds_one_account_per_role(db_session: Session) -> None:
    assert seed_test_accounts(db_session) == 4

    rows = db_session.execute(select(User.external_id, User.name, User.role))
    # The names match frontend/src/features/auth/handlers.ts.
    assert {tuple(row) for row in rows} == {
        ("student1", "สมชาย ทดสอบ", "student"),
        ("student2", "สุดา ตัวอย่าง", "student"),
        ("instructor1", "อ.วิภา ทดสอบ", "instructor"),
        ("admin1", "ผู้ดูแล ทดสอบ", "admin"),
    }


def test_students_have_different_programmes(db_session: Session) -> None:
    seed_test_accounts(db_session)

    rows = db_session.execute(select(User.external_id, User.programme))
    assert {external_id: programme for external_id, programme in rows} == {
        "student1": "MTH",
        "student2": "CS",
        "instructor1": None,
        "admin1": None,
    }


def test_seed_twice_changes_nothing(db_session: Session) -> None:
    seed_test_accounts(db_session)
    # A row that differs from the seed data shows that the second run does not update it.
    db_session.execute(update(User).where(User.external_id == "student1").values(name="ชื่อที่แก้แล้ว"))
    before = all_users(db_session)

    assert seed_test_accounts(db_session) == 0
    assert all_users(db_session) == before


def test_demo_people_cannot_sign_in(db_session: Session, auth_client, assert_problem) -> None:
    seed_test_accounts(db_session)
    assert seed_demo_people(db_session) == len(DEMO_IDS)
    assert set(db_session.scalars(select(User.external_id))) == {*TEST_IDS, *DEMO_IDS}

    with auth_client(create_app()) as client:
        listed = client.get("/api/auth/mock/accounts").json()["items"]
        assert [account["account_id"] for account in listed] == list(TEST_IDS)
        for external_id in DEMO_IDS:
            response = client.post("/api/auth/mock/login", json={"account_id": external_id})
            assert_problem(response, 401, "unknown_account")
            assert "set-cookie" not in response.headers


def test_refuses_production() -> None:
    # Nothing listens on port 1: a connection attempt would fail with a different message.
    result = subprocess.run(
        [sys.executable, "-m", "app.seed"],
        cwd=BACKEND_DIR,
        env={
            **os.environ,
            "APP_ENV": "production",
            "DATABASE_URL": "postgresql+psycopg://nobody@127.0.0.1:1/none",
        },
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.startswith("Refused to seed: APP_ENV is production.")
    assert "Traceback" not in result.stderr


def test_command_prints_only_the_counts(
    backend_module: Callable[..., subprocess.CompletedProcess[str]], empty_database_url: str
) -> None:
    backend_module(empty_database_url, "-m", "app.migrate")

    first = backend_module(empty_database_url, "-m", "app.seed")
    second = backend_module(empty_database_url, "-m", "app.seed")

    # The exact lines, so no programme is printed either.
    assert first.stdout.splitlines() == [
        "Added 4 test account(s)",
        "Added 17 demo user(s)",
        "Courses: 30 inserted, 0 updated, 0 skipped",
        "Sections: 60 inserted, 0 updated, 0 skipped",
    ]
    assert second.stdout.splitlines() == [
        "Added 0 test account(s)",
        "Added 0 demo user(s)",
        "Courses: 0 inserted, 0 updated, 30 skipped",
        "Sections: 0 inserted, 0 updated, 60 skipped",
    ]
    output = first.stdout + first.stderr + second.stdout + second.stderr
    for external_id in (*TEST_IDS, *DEMO_IDS):
        assert external_id not in output

    # The command committed the accounts.
    engine = create_engine(empty_database_url, poolclass=pool.NullPool)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(User)) == 21
