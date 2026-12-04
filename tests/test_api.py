import json
from concurrent.futures import ThreadPoolExecutor

CALL = {"call_id": "CALL-10024", "agent_id": "AGENT01", "customer_id": "USER01", "transcript": [
    {"speaker": "customer", "text": "I want to know my account balance."},
    {"speaker": "agent", "text": "Your account number is 123456789 and your balance is ₹50,000."}]}


def test_example_use_case(server):
    status, audit = server("POST", "/api/calls", CALL)
    assert status == 201
    assert (audit["compliance_status"], audit["risk_level"], audit["alert"]) == ("FAILED", "CRITICAL", True)
    status, report = server("GET", "/api/calls/CALL-10024/report")
    assert status == 200 and "123456789" not in report and "FAILED" in report
    assert server("GET", "/api/analytics")[1]["critical_alerts"] == 1


def test_duplicate_is_idempotent_and_conflict_rejected(server):
    server("POST", "/api/calls", CALL)
    assert server("POST", "/api/calls", CALL)[0] == 200
    assert server("POST", "/api/calls", {**CALL, "agent_id": "OTHER"})[0] == 409
    assert server("GET", "/api/calls")[1]["total"] == 1


def test_concurrent_duplicates_create_one_record(server):
    with ThreadPoolExecutor(20) as pool:
        codes = sorted(pool.map(lambda _: server("POST", "/api/calls", CALL)[0], range(60)))
    assert codes.count(201) == 1 and codes.count(200) == 59
    stats = server("GET", "/api/analytics")[1]
    assert stats["total_calls"] == 1 and stats["violations"] == 2


def test_database_holds_no_raw_pii(server):
    server("POST", "/api/calls", CALL)
    repo = server.app.state.repo
    assert "123456789" not in json.dumps(repo._fetch("SELECT * FROM calls"))


def test_bad_input(server):
    assert server("POST", "/api/calls", b"{nope")[0] == 400
    status, body = server("POST", "/api/calls", {**CALL, "transcript": [{"speaker": "x", "text": "9876543210"}]})
    assert status == 422 and "9876543210" not in json.dumps(body)
    assert server("POST", "/api/calls", {**CALL, "call_id": "9876543210"})[0] == 422
    assert server("POST", "/api/calls", b"x" * 2_100_000)[0] == 413
    assert server("GET", "/api/calls/missing")[0] == 404
    assert server("GET", "/api/calls?limit=abc")[0] == 422


def test_search_batch_and_filters(server):
    batch = [CALL, {**CALL, "call_id": "OK_1", "transcript": [{"speaker": "agent", "text": "How can I help you today"}]},
             {"bad": 1}]
    results = server("POST", "/api/calls/batch", batch)[1]["results"]
    assert [("error" in r) for r in results] == [False, False, True]
    assert server("GET", "/api/calls?status=FAILED")[1]["total"] == 1
    assert server("GET", "/api/calls?q=ok_")[1]["total"] == 1
    assert server("GET", "/api/calls?q=%25")[1]["total"] == 0


def test_api_key(server):
    server.app.state.api_key = "k"
    assert server("POST", "/api/calls", CALL)[0] == 401
    assert server("POST", "/api/calls", CALL, {"x-api-key": "k"})[0] == 201


def test_health_and_docs(server):
    assert server("GET", "/health")[1]["status"] == "ok"
    assert "CallIn" in server("GET", "/openapi.json")[1]["components"]["schemas"]
