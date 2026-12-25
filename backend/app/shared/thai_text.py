"""Thai text normalisation, shared by the course import and keyword search (SCRUM-19 design §2)."""

import re
import unicodedata

_ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")
# NIKHAHIT, an optional tone mark, then SARA AA: typed instead of SARA AM.
_SPLIT_SARA_AM = re.compile("\u0e4d([\u0e48-\u0e4b]?)\u0e32")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Return `text` with no zero-width characters, in NFC, with SARA AM joined and single spaces.

    Zero-width characters go first, so that one between NIKHAHIT and SARA AA cannot stop the join.
    """
    text = _ZERO_WIDTH.sub("", text)
    text = unicodedata.normalize("NFC", text)
    text = _SPLIT_SARA_AM.sub("\\1\u0e33", text)
    return _SPACES.sub(" ", text).strip()
