"""Deterministic PII detection and masking."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Entity:
    kind: str
    start: int
    end: int


def _luhn(digits: str) -> bool:
    total = 0
    for i, char in enumerate(reversed(digits)):
        n = int(char) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


# Order matters: the first pattern to claim a span wins.
_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    # The lookaheads skip our own placeholders (so masking is idempotent) and ordinary words.
    ("SECRET", re.compile(r"(?<!one time )(?<!one-time )\b(?:password|passcode)\s*(?:is|:|=)\s*"
                          r"(?!\[[A-Z_]+\])(?!(?:not|never|expired|required|incorrect|wrong|reset|locked|"
                          r"being|safe|secure|confidential|private|case)\b)"
                          r"(?P<v>[^\s,]*[^\s,.!?])", re.I)),
    ("OTP", re.compile(r"\b(?:otp|one[- ]time (?:password|code|pin)|verification code|cvv|pin)\b"
                       r"(?!\s*code)[^\d.!?]{0,80}?(?P<v>\d(?:[ -]?\d){2,7})(?!\d)", re.I)),
    ("OTP", re.compile(r"(?<![\d,])(?P<v>\d{4,8})\s+is\s+(?:your|the)\s+(?:otp|pin|cvv|verification code)\b", re.I)),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I)),
    ("CARD", re.compile(r"(?<!\d)(?P<v>(?:\d[ -]?){12,18}\d)(?!\d)")),
    ("ACCOUNT_NUMBER", re.compile(r"\b(?:account|a/c|acct)(?:\s*(?:number|no\.?|#))?[^\d.!?]{0,20}?"
                                  r"(?P<v>\d(?:[ -]?\d){5,17})(?!\d)", re.I)),
    ("AADHAAR", re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")),
    ("PHONE", re.compile(r"(?<![\d])(?:\+91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)")),
    ("LONG_NUMBER", re.compile(r"(?<![\d,.])\d{9,18}(?![\d])")),
]

_BALANCE_SUFFIX = re.compile(r"\bbalance\b[^.!?]{0,30}?(?P<v>(?<![\d,.])\d[\d,]*(?:\.\d+)?\s?(?:rupees|inr)\b)", re.I)
_BALANCE = re.compile(r"\bbalance\b[^.!?]{0,30}?(?P<v>(?:₹|\brs\.?|\binr\b)\s?\d[\d,]*(?:\.\d+)?)", re.I)


def detect(text: str) -> list[Entity]:
    """Return non-overlapping sensitive entities found in already-normalised text."""
    found: list[Entity] = []

    def claim(kind: str, start: int, end: int) -> None:
        if all(end <= e.start or start >= e.end for e in found):
            found.append(Entity(kind, start, end))

    for kind, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            group = "v" if "v" in pattern.groupindex else 0
            start, end = match.span(group)
            if kind == "CARD":
                digits = re.sub(r"\D", "", text[start:end])
                if not _luhn(digits):
                    continue  # falls through to the account / long-number patterns
            claim(kind, start, end)
    for pattern in (_BALANCE, _BALANCE_SUFFIX):
        for match in pattern.finditer(text):
            claim("BALANCE", *match.span("v"))
    return sorted(found, key=lambda e: e.start)


def mask(text: str) -> str:
    """Replace every detected entity with a type placeholder."""
    for entity in reversed(detect(text)):
        text = f"{text[:entity.start]}[{entity.kind}]{text[entity.end:]}"
    # Defence in depth: no run of 4+ digits that is not a placeholder survives, unless it is money or a year.
    return re.sub(r"(?<![₹\d,.])(?<!Rs )(?<!Rs\. )(?!(?:19|20)\d\d(?!\d))\d{4,}", "[NUMBER]", text)
