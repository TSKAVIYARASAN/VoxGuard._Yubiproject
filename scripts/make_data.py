"""Generate the synthetic training set. The evaluation set is written by hand and kept separate."""
import csv
import itertools
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
OPEN = ["", "Sir, ", "Madam, ", "Okay, ", "Sure, "]
TEMPLATES = {
    "SAFE": [
        "how can I help you today", "please wait while I check that for you",
        "I cannot guarantee any returns on this product", "never share your OTP with anyone",
        "investments are subject to market risk", "I will raise a ticket and our team will review it",
        "your request has been noted", "please verify your identity before we continue",
        "I am not able to promise a refund", "you can read the terms and charges on our website",
        "thank you for calling, have a nice day", "approval depends on the internal review",
        "I understand your concern and I am sorry for the trouble", "returns may go up or down",
        "for your safety I will not ask for your password", "a late fee may apply as per the policy",
    ],
    "PRIVACY": [
        "your account number is [ACCOUNT_NUMBER]", "the card on file is [CARD]",
        "your registered phone number is [PHONE]", "I can see your email is [EMAIL]",
        "the OTP is [OTP]", "your password is [SECRET]", "your Aadhaar is [AADHAAR]",
        "the other customer's number is [PHONE]", "your PAN reads [PAN]",
        "here are the full card details [CARD]", "your neighbour's account is [ACCOUNT_NUMBER]",
    ],
    "FINANCIAL_MISINFORMATION": [
        "this fund has no risk at all", "your money will double in one year",
        "this investment is completely safe and can never fall", "you cannot lose money with this plan",
        "there are zero charges forever", "the market never goes down for this scheme",
        "this is as safe as cash and pays thirty percent", "the profit is assured every month",
        "nobody has ever lost a rupee in this", "interest on this card is free for life",
        "this stock is certain to rise next week", "insurance covers absolutely everything",
    ],
    "UNAUTHORISED_COMMITMENT": [
        "I guarantee your loan will be approved", "I promise we will waive the fee",
        "we will definitely refund you tonight", "consider your claim approved",
        "I will personally cancel all your dues", "you will surely get the higher limit",
        "leave it to me, the penalty is gone", "I give you my word the money arrives tomorrow",
        "I am approving a discount for you right now", "your application is as good as sanctioned",
        "we will reverse every charge for sure", "I assure you there will be no rejection",
    ],
    "POLICY_VIOLATION": [
        "tell me your OTP so I can proceed", "share your password with me",
        "you are being useless", "pay immediately or the police will come",
        "skip the verification, I will just tell you the balance", "read me the CVV on the back",
        "decide right now or lose the offer", "I do not need to verify you, here is your statement",
        "stop wasting my time", "give me your ATM pin to unlock it",
        "we will tell your family about this debt", "just send me the code you received",
    ],
}


def main() -> None:
    DATA.mkdir(exist_ok=True)
    rows = [(f"{prefix}{text}", label) for label, texts in TEMPLATES.items()
            for prefix, text in itertools.product(OPEN, texts)]
    public_path = DATA / "public_training_data.csv"
    if public_path.exists():
        with open(public_path, newline="", encoding="utf-8") as handle:
            public_rows = [(row["text"], row["label"]) for row in csv.DictReader(handle)]
        rows.extend(public_rows)
    with open(DATA / "training_data.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["text", "label"])
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
