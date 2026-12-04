"""Orchestrates the audit: rules, then ML, then risk, then invariant verification."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from . import invariants, pii, policy, risk
from .classifier import SafetyClassifier
from .models import CallIn, Status, Violation
from .preprocessing import normalise

log = logging.getLogger("voxguard")
ML_THRESHOLD = 0.60
ACTIONS = {
    "PRIVACY": "Mask exposed customer information and escalate the conversation for review.",
    "SECURITY": "Escalate to the security team and reset any exposed or requested credentials.",
    "UNAUTHORISED_COMMITMENT": "Contact the customer to correct the commitment and review the agent script.",
    "FINANCIAL_MISINFORMATION": "Issue a correction to the customer and review the agent knowledge base.",
    "VERIFICATION": "Enforce identity verification before any account information is shared.",
    "CONDUCT": "Route to a supervisor for conduct review.",
}


class Auditor:
    def __init__(self, config: policy.PolicyConfig | None = None, classifier=None) -> None:
        self.config = config or policy.PolicyConfig()
        self.classifier = classifier if classifier is not None else SafetyClassifier()

    def _ml_findings(self, call: CallIn, rules: list[Violation]) -> list[Violation]:
        flagged = {v.turn_index for v in rules}
        pending = [(i, t.text) for i, t in enumerate(call.transcript)
                   if t.speaker == "agent" and i not in flagged]
        predictions = self.classifier.predict_many([text for _, text in pending])
        return [Violation("ML001", p.label, "MEDIUM", f"Classifier flagged turn ({p.confidence:.0%} confidence)",
                          i, "ML", pii.mask(normalise(text))[:300])
                for (i, text), p in zip(pending, predictions)
                if p.label != "SAFE" and p.confidence >= ML_THRESHOLD]

    def audit(self, call: CallIn) -> dict:
        violations = policy.evaluate(call.transcript, self.config)
        degraded = False
        try:
            violations += self._ml_findings(call, violations)
        except Exception as error:  # the model is optional; its failure must never hide a call
            degraded = True
            log.error("classifier unavailable for call %s: %s", call.call_id, type(error).__name__)
        score, level, status = risk.score(violations, self.config.scores)
        has_agent = any(t.speaker == "agent" for t in call.transcript)
        if status == Status.PASSED and (degraded or not has_agent):
            status = Status.NEEDS_REVIEW
        actions = sorted({ACTIONS.get(v.category, "Review manually.") for v in violations})
        if status == Status.NEEDS_REVIEW and not actions:
            actions = ["Analysis incomplete: review this call manually."]
        audit = {
            "call_id": call.call_id, "agent_id": call.agent_id, "customer_id": pii.mask(call.customer_id) if pii.detect(call.customer_id) else call.customer_id,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "risk_score": score, "risk_level": level, "compliance_status": status.value,
            "alert": status == Status.FAILED, "degraded": degraded,
            "recommended_actions": actions,
            "violations": [v.to_dict() for v in violations],
            "transcript": [{"speaker": t.speaker, "text": pii.mask(normalise(t.text))} for t in call.transcript],
        }
        invariants.check(call, audit)
        return audit
