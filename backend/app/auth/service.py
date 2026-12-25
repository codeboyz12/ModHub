"""Business logic of sign-in, sessions and test accounts."""

from sqlalchemy.orm import Session

from app.auth import repository

# Invented people (SCRUM-16 design §4). The names match frontend/src/features/auth/handlers.ts.
# The two students have different programmes, so the programme filter can be shown.
TEST_ACCOUNTS = [
    {
        "external_id": "student1",
        "name": "สมชาย ทดสอบ",
        "role": "student",
        "programme": "MTH",
    },
    {
        "external_id": "student2",
        "name": "สุดา ตัวอย่าง",
        "role": "student",
        "programme": "CS",
    },
    {
        "external_id": "instructor1",
        "name": "อ.วิภา ทดสอบ",
        "role": "instructor",
        "programme": None,
    },
    {
        "external_id": "admin1",
        "name": "ผู้ดูแล ทดสอบ",
        "role": "admin",
        "programme": None,
    },
]


def seed_test_accounts(session: Session) -> int:
    """Add the missing test accounts and return how many were added. The caller commits."""
    return repository.insert_new_users(session, TEST_ACCOUNTS)
