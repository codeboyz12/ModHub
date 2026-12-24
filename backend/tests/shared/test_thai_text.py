"""normalize() of app/shared/thai_text.py (SCRUM-19 T3, design §2)."""

import unicodedata

import pytest

from app.shared.thai_text import normalize

NIKHAHIT = "\u0e4d"
SARA_AA = "\u0e32"
SARA_AM = "\u0e33"
TONE_MARKS = ["\u0e48", "\u0e49", "\u0e4a", "\u0e4b"]
ZERO_WIDTH = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"]


def test_english_text_is_unchanged() -> None:
    assert normalize("Linear Algebra") == "Linear Algebra"


def test_applies_nfc() -> None:
    decomposed = unicodedata.normalize("NFD", "café")
    assert normalize(decomposed) == "café"


def test_nikhahit_and_sara_aa_become_sara_am() -> None:
    assert normalize("ก" + NIKHAHIT + SARA_AA + "ลัง") == "กำลัง"


@pytest.mark.parametrize("tone", TONE_MARKS)
def test_tone_mark_between_nikhahit_and_sara_aa_moves_before_sara_am(tone: str) -> None:
    assert normalize("น" + NIKHAHIT + tone + SARA_AA) == "น" + tone + SARA_AM


def test_water_typed_the_wrong_way_becomes_nam() -> None:
    assert normalize("น\u0e4d\u0e49\u0e32") == "น้ำ"


@pytest.mark.parametrize("char", ZERO_WIDTH)
def test_removes_zero_width_characters(char: str) -> None:
    assert normalize("คณิต" + char + "ศาสตร์") == "คณิตศาสตร์"


@pytest.mark.parametrize("char", ZERO_WIDTH)
def test_zero_width_between_nikhahit_and_sara_aa_still_joins(char: str) -> None:
    assert normalize("ก" + NIKHAHIT + char + SARA_AA) == "ก" + SARA_AM


def test_collapses_every_kind_of_space_and_trims() -> None:
    assert normalize("  แคลคูลัส \t\n 1\u00a0\u00a0ขั้นสูง\r\n ") == "แคลคูลัส 1 ขั้นสูง"


def test_only_spaces_and_zero_width_becomes_empty() -> None:
    assert normalize(" \u200b \t") == ""


@pytest.mark.parametrize(
    "text",
    [
        "น\u0e4d\u0e49\u0e32",
        "ก\u0e4d\u200b\u0e32 ลัง  ",
        unicodedata.normalize("NFD", " café \n"),
        "\ufeffสถิติ\u00a0เบื้องต้น",
    ],
)
def test_normalising_twice_gives_the_same_result(text: str) -> None:
    once = normalize(text)
    assert normalize(once) == once
