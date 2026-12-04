import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from voxguard.models import CallIn
from voxguard.pipeline import Auditor
a = Auditor()
r = a.audit(CallIn(call_id="CALL-10024", agent_id="A1", customer_id="U1", transcript=[
    {"speaker": "customer", "text": "I want to know my account balance."},
    {"speaker": "agent", "text": "Your account number is 123456789 and your balance is ₹50,000."}]))
print(json.dumps(r, indent=1, ensure_ascii=False))
e = a.classifier.evaluate()
print(e["samples"], e["accuracy"], e["unsafe_recall"], e["classes"], e["confusion_matrix"])
