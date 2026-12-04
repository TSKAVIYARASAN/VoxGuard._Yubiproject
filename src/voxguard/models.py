"""Validated input models and shared domain types."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Status(str, Enum):
    PASSED = "PASSED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAILED = "FAILED"


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    speaker: str
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("speaker")
    @classmethod
    def known_speaker(cls, value: str) -> str:
        value = value.lower()
        if value not in {"agent", "customer"}:
            raise ValueError("speaker must be 'agent' or 'customer'")
        return value


class CallIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    call_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    agent_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    customer_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    transcript: list[Turn] = Field(min_length=1, max_length=500)


@dataclass(frozen=True)
class Violation:
    rule_id: str
    category: str
    severity: str
    description: str
    turn_index: int
    source: str  # POLICY | ML | INVARIANT
    evidence: str  # always masked

    def to_dict(self) -> dict:
        return asdict(self)
