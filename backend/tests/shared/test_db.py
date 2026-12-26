"""The shared database engine (SCRUM-16 design §6)."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.shared.db import get_engine

SECRET = "6501234567"  # stands for an external_id


def test_database_errors_hide_parameter_values() -> None:
    # Errors reach the server log, and a parameter may be an external_id.
    with get_engine().connect() as connection:
        with pytest.raises(ProgrammingError) as error:
            connection.execute(
                text("SELECT 1 FROM no_such_table WHERE external_id = :external_id"),
                {"external_id": SECRET},
            )

    assert "no_such_table" in str(error.value)
    assert SECRET not in str(error.value)
