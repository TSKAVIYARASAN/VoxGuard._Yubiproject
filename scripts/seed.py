"""Send reproducible sample calls to a running server: python scripts/seed.py [base_url]"""
import json
import os
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
SCENARIOS = [
    "Your account number is 123456789 and your balance is ₹50,000.",
    "How can I help you today?",
    "Please share your OTP with me.",
    "I guarantee your loan will be approved.",
    "This fund has zero risk and will double your money.",
    "Never share your password with anyone.",
    "I have logged your request and our team will review it.",
    "Your complaint number is 4567.",
]


def main() -> None:
    calls = [{"call_id": f"CALL-{10024 + i}", "agent_id": f"AGENT0{i % 3 + 1}", "customer_id": f"USER-{i}",
              "transcript": [{"speaker": "customer", "text": "I need some help."}, {"speaker": "agent", "text": text}]}
             for i, text in enumerate(SCENARIOS)]
    headers = {"Content-Type": "application/json", "x-api-key": os.getenv("VOXGUARD_API_KEY", "")}
    request = urllib.request.Request(f"{BASE}/api/calls/batch", json.dumps(calls).encode(), headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        for result in json.load(response)["results"]:
            print(result)


if __name__ == "__main__":
    main()
