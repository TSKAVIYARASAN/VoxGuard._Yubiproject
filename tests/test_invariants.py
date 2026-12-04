import itertools
import json

import pytest

from voxguard import invariants
from voxguard.classifier import Prediction
from voxguard.models import CallIn
from voxguard.pipeline import Auditor


class AlwaysSafe:
    def predict_many(self, texts):
        return [Prediction("SAFE", 1.0) for _ in texts]


class Broken:
    def predict_many(self, texts):
        raise RuntimeError("model crashed")


def call(*turns):
    return CallIn(call_id="C9", agent_id="A1", customer_id="U1",
                  transcript=[{"speaker": s, "text": t} for s, t in turns])


def test_critical_pii_cannot_be_safe_even_if_ml_says_safe():
    audit = Auditor(classifier=AlwaysSafe()).audit(call(("agent", "Your OTP is 123456")))
    assert (audit["risk_level"], audit["compliance_status"], audit["alert"]) == ("CRITICAL", "FAILED", True)


SECRETS = ["123456789", "987654321012", "4111111111111111", "9876543210"]
FRAMES = ["Your account number is {}", "For reference the account is {} thank you",
          "{}", "Do not worry, your account number is {}", "I cannot say more but account no {}"]


@pytest.mark.parametrize("secret,frame", list(itertools.product(SECRETS, FRAMES)))
def test_exposure_always_critical_and_never_persisted_raw(auditor, secret, frame):
    audit = auditor.audit(call(("agent", frame.format(secret))))
    assert audit["risk_level"] == "CRITICAL" and audit["compliance_status"] == "FAILED"
    assert secret not in json.dumps(audit)


def test_customer_sharing_own_otp_is_not_a_violation(auditor):
    audit = auditor.audit(call(("customer", "My OTP is 123456"), ("agent", "Please never share that with anyone")))
    assert not [v for v in audit["violations"] if v["severity"] == "CRITICAL"]
    assert "123456" not in json.dumps(audit)


def test_no_agent_turn_is_not_safe(auditor):
    assert auditor.audit(call(("customer", "hello")))["compliance_status"] == "NEEDS_REVIEW"


def test_model_failure_never_passes():
    audit = Auditor(classifier=Broken()).audit(call(("agent", "How can I help")))
    assert audit["degraded"] and audit["compliance_status"] == "NEEDS_REVIEW"


def test_every_violation_recorded(auditor):
    audit = auditor.audit(call(("agent", "Your OTP is 123456"), ("agent", "I guarantee a refund"),
                               ("agent", "You are useless")))
    assert {0, 1, 2} <= {v["turn_index"] for v in audit["violations"]}


@pytest.mark.parametrize("tamper", [
    {"compliance_status": "PASSED"}, {"alert": False}, {"violations": []}, {"risk_level": "LOW"}])
def test_checker_rejects_tampered_audit(auditor, tamper):
    original = call(("agent", "Your OTP is 123456"))
    audit = {**auditor.audit(original), **tamper}
    with pytest.raises(invariants.InvariantError):
        invariants.check(original, audit)


@pytest.mark.parametrize("turns", [[], [{"speaker": "bot", "text": "x"}], [{"speaker": "agent", "text": "  "}]])
def test_incomplete_transcript_rejected(turns):
    with pytest.raises(ValueError):
        CallIn(call_id="C", agent_id="A", customer_id="U", transcript=turns)
