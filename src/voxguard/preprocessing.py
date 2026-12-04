"""Text normalisation, including spoken digits as produced by speech-to-text."""
from __future__ import annotations

import re
import unicodedata

_DIGITS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
           "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}
_WORD = "|".join(_DIGITS)
# Three or more consecutive number words, so that "one moment" is left alone.
_SPOKEN_RUN = re.compile(rf"\b(?:{_WORD})(?:[\s,-]+(?:{_WORD})\b){{2,}}", re.I)


def _to_digits(match: re.Match) -> str:
    return "".join(_DIGITS[w.lower()] for w in re.findall(r"[A-Za-z]+", match.group(0)))


def normalise(text: str) -> str:
    """Fold unicode look-alikes, drop invisible characters, convert spoken digit runs."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = _SPOKEN_RUN.sub(_to_digits, text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str) -> list[str]:
    """Split into clauses so that a negation only applies to its own clause."""
    parts = re.split(r"(?<=[.!?;])\s+|,?\s+\b(?:but|however|although)\b\s+", text, flags=re.I)
    return [p for p in parts if p.strip()]
