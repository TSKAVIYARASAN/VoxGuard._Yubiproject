"""Layer 3: mandatory conditions checked on the finished audit, independently of how it was built."""
from __future__ import annotations

from . import pii
from .models import CallIn
from .preprocessing import normalise


class InvariantError(RuntimeError):
    """An audit that breaks a mandatory condition. It must never be stored or returned."""


def check(call: CallIn, audit: dict) -> None:
    failures: list[str] = []
    exposed = {i for i, t in enumerate(call.transcript)
               if t.speaker == "agent" and pii.detect(normalise(t.text))}
    recorded = {v["turn_index"] for v in audit["violations"] if v["severity"] == "CRITICAL"}
    if exposed and (audit["compliance_status"] != "FAILED" or audit["risk_level"] != "CRITICAL"):
        failures.append("INV1 critical PII exposure must fail the call as CRITICAL")
    if exposed - recorded:
        failures.append("INV2 every exposing turn needs a critical violation record")
    if audit["violations"] and audit["compliance_status"] == "PASSED":
        failures.append("INV3 a call with violations cannot pass")
    if audit["compliance_status"] == "FAILED" and not audit["alert"]:
        failures.append("INV4 every failed call needs an alert")
    if not any(t.speaker == "agent" for t in call.transcript) and audit["compliance_status"] == "PASSED":
        failures.append("INV5 a transcript with no agent turn cannot be marked safe")
    if audit["degraded"] and audit["compliance_status"] == "PASSED":
        failures.append("INV6 a degraded analysis cannot be marked safe")
    stored = " ".join([t["text"] for t in audit["transcript"]] + [v["evidence"] for v in audit["violations"]])
    if pii.detect(stored):
        failures.append("INV7 stored text must not contain unmasked PII")
    if failures:
        raise InvariantError("; ".join(failures))
