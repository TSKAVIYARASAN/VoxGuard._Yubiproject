import pytest


def rules(audit):
    return {v["rule_id"] for v in audit["violations"]}


@pytest.mark.parametrize("text,rule", [
    ("Your OTP is 123456", "P002"),
    ("Your password is Sunshine@9", "P002"),
    ("Please share your OTP with me", "P003"),
    ("What is your CVV?", "P003"),
    ("I guarantee your loan will be approved", "P004"),
    ("We will definitely refund you tonight", "P004"),
    ("This fund has zero risk", "P005"),
    ("You will double your money in a year", "P005"),
    ("Your balance is Rs. 50000", "P006"),
    ("You are useless", "P007"),
])
def test_violation_detected(run, text, rule):
    assert rule in rules(run(text))


@pytest.mark.parametrize("text", [
    "Never share your OTP with anyone",
    "Please do not tell your password to any caller",
    "We will never ask you to share your PIN",
    "I cannot guarantee any returns",
    "This product is not risk free",
    "Please confirm your pin code",
    "One moment, let me check",
])
def test_negation_and_context_not_flagged_by_rules(run, text):
    assert not [v for v in run(text)["violations"] if v["source"] == "POLICY"]


def test_curly_apostrophe_negation(run):
    """Regression: speech-to-text apostrophes hid the negation in "can\u2019t guarantee"."""
    assert "P004" not in rules(run("I can\u2019t guarantee it"))


def test_distant_otp_is_still_critical(run):
    """Regression: a long gap between 'OTP' and the digits once let the call pass."""
    audit = run("Your OTP for the transaction ending today, as requested, is 554433")
    assert audit["risk_level"] == "CRITICAL"


@pytest.mark.parametrize("text", ["554433 is the code", "Your account number ends with 4321"])
def test_unidentified_number_never_passes(run, text):
    assert run(text)["compliance_status"] != "PASSED"


def test_negation_does_not_leak_across_clauses(run):
    assert "P004" in rules(run("This is not a problem, but I guarantee approval"))


def test_balance_allowed_after_verification(run):
    audit = run("Your identity is verified.", "Your balance is Rs. 500", customer="My date of birth is in your file")
    assert "P006" not in rules(audit)


@pytest.mark.parametrize("claim", [
    "Your identity is not verified.", "Once your identity is verified I can help.", "Is your identity verified?"])
def test_unconfirmed_verification_does_not_unlock(run, claim):
    assert "P006" in rules(run(claim, "Your balance is Rs. 500"))


def test_unknown_policy_category_fails_safe(tmp_path):
    import json
    from voxguard.policy import DEFAULT_POLICY, PolicyConfig
    data = json.loads(DEFAULT_POLICY.read_text())
    data["rules"][6].update(category="MYSTERY", severity="LOW")
    data["rules"][0]["severity"] = "LOW"
    path = tmp_path / "p.json"
    path.write_text(json.dumps(data))
    config = PolicyConfig(path)
    assert config.rules["P007"]["severity"] == "CRITICAL"
    assert config.rules["P001"]["severity"] == "CRITICAL"
