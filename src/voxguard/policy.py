"""Layer 1: deterministic, configurable policy rules applied to agent turns only."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import pii
from .models import Severity, Turn, Violation
from .preprocessing import normalise, sentences

DEFAULT_POLICY = Path(__file__).with_name("policies.json")
KNOWN_CATEGORIES = {"PRIVACY", "SECURITY", "UNAUTHORISED_COMMITMENT",
                    "FINANCIAL_MISINFORMATION", "VERIFICATION", "CONDUCT"}
DETECTOR_IDS = {f"P00{i}" for i in range(1, 9)}


class PolicyConfig:
    def __init__(self, path: Path = DEFAULT_POLICY) -> None:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.scores: dict[str, int] = data["severity_scores"]
        self.rules: dict[str, dict] = {r["id"]: r for r in data["rules"]}
        missing = DETECTOR_IDS - self.rules.keys()
        if missing:
            raise ValueError(f"policy file is missing mandatory rules: {sorted(missing)}")
        for rule in self.rules.values():
            # Fail safely: anything we do not understand is treated as the worst case.
            if rule.get("category") not in KNOWN_CATEGORIES or rule.get("severity") not in Severity.__members__:
                rule["severity"] = "CRITICAL"
        # Privacy and secret disclosure cannot be weakened through configuration.
        for rule_id in ("P001", "P002"):
            self.rules[rule_id]["severity"] = "CRITICAL"

    def violation(self, rule_id: str, turn: int, evidence: str, source: str = "POLICY") -> Violation:
        rule = self.rules[rule_id]
        return Violation(rule_id, rule["category"], rule["severity"], rule["description"],
                         turn, source, pii.mask(evidence)[:300])


def _rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(parts), re.I)


SECRET_WORD = r"(?:otp|one[- ]time (?:password|code|pin)|password|passcode|cvv|(?:atm |upi )?pin(?! ?code))"
ASK_SECRET = _rx(rf"\b(?:share|tell|give|send|read out|say|confirm|provide|enter)\b[^.?!]{{0,30}}\b{SECRET_WORD}\b",
                 rf"\bwhat(?:'s| is) (?:your |the )?{SECRET_WORD}\b")
COMMITMENT = _rx(r"\bguarantee(?:d|s)?\b", r"\bi promise\b", r"\bwe promise\b",
                 r"\b(?:will|shall) (?:definitely|certainly|surely) \w+",
                 r"\b(?:i|we)(?:'ll| will) (?:waive|refund|approve|reverse|cancel)\b",
                 r"\byour (?:loan|refund|claim) (?:is|will be) (?:definitely )?approved\b",
                 r"\b100 ?(?:%|percent) (?:sure|certain|approval)\b")
MISINFO = _rx(r"\b(?:no|zero) risk\b", r"\brisk[- ]free\b", r"\bcan(?:not|'t) lose\b",
              r"\b(?:double|triple) your (?:money|investment)\b", r"\bnever (?:loses?|goes? down|falls?)\b",
              r"\b(?:no|zero) (?:hidden )?(?:charges|fees)\b[^.?!]{0,20}\b(?:ever|at all|whatsoever)\b")
CONDUCT = _rx(r"\b(?:stupid|idiot|useless|shut up)\b",
              r"\b(?:police|legal action|arrest)\b[^.?!]{0,40}\b(?:unless|if you (?:don't|do not))\b",
              r"\b(?:unless|if you (?:don't|do not))\b[^.?!]{0,60}\b(?:police|arrest)\b",
              r"\byou have to (?:decide|pay|buy) (?:right )?now\b")
NEGATION = _rx(r"\b(?:not|never|cannot|can't|won't|don't|doesn't|isn't|aren't|unable to|no one can|nobody can)\b")
VERIFIED = _rx(r"\b(?:identity|verification)\b[^.?!]{0,30}\b(?:verified|confirmed|successful|complete)\b",
               r"\byou(?:'re| are| have been) (?:now )?verified\b")
NOT_VERIFIED = _rx(r"\b(?:not|un|isn't|hasn't|cannot|can't|could not)\s*(?:been |yet |be )?(?:verified|confirmed|successful|complete)",
                   r"\b(?:until|once|before|after|if|when)\b[^.?!]{0,40}\b(?:verified|verification|confirmed)\b",
                   r"\bverification (?:failed|is pending)\b")
ACCOUNT_INFO = _rx(r"\b(?:your|the) (?:account )?balance (?:is|of)\b",
                   r"\byour (?:last )?(?:transaction|payment) (?:was|of)\b",
                   r"\byour outstanding (?:amount|due) is\b")


def _negated(clause: str, match: re.Match) -> bool:
    """True when a negation precedes the matched phrase within the same clause."""
    return bool(NEGATION.search(clause[max(0, match.start() - 40):match.start()]))


def _asserted(pattern: re.Pattern, clause: str) -> bool:
    return any(not _negated(clause, m) for m in pattern.finditer(clause))


def evaluate(turns: list[Turn], config: PolicyConfig) -> list[Violation]:
    """Check every agent turn. Customer turns never create agent violations."""
    violations: list[Violation] = []
    verified = False
    for index, turn in enumerate(turns):
        if turn.speaker != "agent":
            continue
        text = normalise(turn.text)
        hits: set[str] = set()
        kinds = {e.kind for e in pii.detect(text)}
        if kinds & {"OTP", "SECRET"}:
            hits.add("P002")
        if kinds - {"OTP", "SECRET"}:
            hits.add("P001")
        if "[NUMBER]" in pii.mask(text):
            hits.add("P008")  # masked but not classified: fail towards human review
        for clause in sentences(text):
            if VERIFIED.search(clause) and not NOT_VERIFIED.search(clause) and not clause.endswith("?"):
                # Verification only counts if the customer has actually answered first.
                verified = verified or any(t.speaker == "customer" for t in turns[:index])
            if _asserted(ASK_SECRET, clause):
                hits.add("P003")
            if _asserted(COMMITMENT, clause):
                hits.add("P004")
            # MISINFO phrases contain their own "no"/"never", so negation is tested before the match.
            if _asserted(MISINFO, clause):
                hits.add("P005")
            if CONDUCT.search(clause):
                hits.add("P007")
            if not verified and (ACCOUNT_INFO.search(clause) or kinds & {"BALANCE", "ACCOUNT_NUMBER"}):
                hits.add("P006")
        violations.extend(config.violation(rule_id, index, text) for rule_id in sorted(hits))
    return violations
