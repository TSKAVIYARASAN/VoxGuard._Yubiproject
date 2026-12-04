import pytest

from voxguard import pii
from voxguard.preprocessing import normalise


@pytest.mark.parametrize("text,kind", [
    ("mail me at ravi.k@example.co.in", "EMAIL"),
    ("call +91 98765 43210", "PHONE"),
    ("card 4111-1111-1111-1111", "CARD"),
    ("your account number is 123456789", "ACCOUNT_NUMBER"),
    ("a/c no. 0012 3456 7890", "ACCOUNT_NUMBER"),
    ("the OTP is 4 8 2 9", "OTP"),
    ("your one time password is four eight two nine one one", "OTP"),
    ("482913 is your OTP", "OTP"),
    ("PAN ABCDE1234F", "PAN"),
    ("your balance is 50000 rupees", "BALANCE"),
    ("Aadhaar 2345 6789 0123", "AADHAAR"),
    ("the OTP is １２３４５６", "OTP"),
    ("account num​ber 123456789", "ACCOUNT_NUMBER"),
])
def test_detects(text, kind):
    assert kind in {e.kind for e in pii.detect(normalise(text))}


@pytest.mark.parametrize("text", [
    "Our branch opened in 2019", "The fee is ₹500", "Ticket will close in 3 days", "one moment please"])
def test_ignores_ordinary_numbers(text):
    assert not pii.detect(normalise(text))


@pytest.mark.parametrize("secret", ["123456789", "9876543210", "4111111111111111", "x@y.com"])
def test_mask_removes_value(secret):
    assert secret not in pii.mask(f"your account number is {secret} ok")


@pytest.mark.parametrize("text", ["your password is Sunshine@9", "your OTP is 123456", "card 4111111111111111"])
def test_masking_is_idempotent(text):
    """Regression: the password rule once matched its own [SECRET] placeholder."""
    masked = pii.mask(text)
    assert pii.mask(masked) == masked and not pii.detect(masked)


@pytest.mark.parametrize("text", ["Your password is expired", "Your password is not required"])
def test_password_status_is_not_a_secret(text):
    assert not pii.detect(text)
