"""Import courses and sections from a CSV file: `uv run python -m app.sync <file.csv>`.

Run it after `app.migrate`. The file format is in specs/S1/SCRUM-19/design.md §3. It prints counts
only, never a value from the file. A file that is wrong or cannot be read ends with exit code 1
and writes nothing.
"""

import argparse
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.courses import Counts
from app.shared.db import get_engine
from app.sync import CsvError, import_csv


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m app.sync", description="Import courses and sections from a CSV file."
    )
    parser.add_argument("file", type=Path, help="the CSV file, UTF-8, one row per section")
    path: Path = parser.parse_args().file

    try:
        # One transaction: committed once at the end, or rolled back as a whole on an error.
        with Session(get_engine()) as session, session.begin():
            counts = import_csv(session, path)
    except CsvError as error:
        sys.exit(f"Import failed, nothing was written: {error}")
    except OSError as error:
        sys.exit(f"Cannot read {path}: {error.strerror}")

    print(f"Courses: {_format(counts.courses)}")
    print(f"Sections: {_format(counts.sections)}")


def _format(counts: Counts) -> str:
    return f"{counts.inserted} inserted, {counts.updated} updated, {counts.skipped} skipped"


if __name__ == "__main__":
    main()
