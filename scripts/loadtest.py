"""Dependency-free load test: python scripts/loadtest.py --total 1000 --concurrency 20 [--rate 50]"""
import argparse
import json
import os
import statistics
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

AGENT_LINES = ["How can I help you today?", "Your account number is 123456789.",
               "I guarantee your loan will be approved.", "I have logged your request."]


def send(base: str, run: str, index: int, due: float) -> tuple[float, bool]:
    if due:
        time.sleep(max(0.0, due - time.perf_counter()))
    call = {"call_id": f"LT-{run}-{index}", "agent_id": f"AGENT{index % 20}", "customer_id": "LOAD",
            "transcript": [{"speaker": "customer", "text": "I need help with my account."},
                           {"speaker": "agent", "text": AGENT_LINES[index % 4]},
                           {"speaker": "customer", "text": "Thank you."},
                           {"speaker": "agent", "text": "Is there anything else?"}]}
    request = urllib.request.Request(f"{base}/api/calls", json.dumps(call).encode(),
                                     {"Content-Type": "application/json",
                                      "x-api-key": os.getenv("VOXGUARD_API_KEY", "")})
    start = due or time.perf_counter()  # with a fixed rate, queueing delay counts as latency
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response.read()
            ok = response.status == 201
    except OSError:
        ok = False
    return (time.perf_counter() - start) * 1000, ok


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--total", type=int, default=1000)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--rate", type=float, default=0, help="fixed arrival rate per second (0 = flat out)")
    args = parser.parse_args()
    run, begin = uuid.uuid4().hex[:8], time.perf_counter()
    with ThreadPoolExecutor(args.concurrency) as pool:
        results = list(pool.map(
            lambda i: send(args.base, run, i, begin + 0.1 + i / args.rate if args.rate else 0), range(args.total)))
    elapsed = time.perf_counter() - begin
    latencies = sorted(r[0] for r in results)
    pick = lambda q: round(latencies[min(len(latencies) - 1, int(q * len(latencies)))], 1)
    print(json.dumps({"total": args.total, "concurrency": args.concurrency, "target_rate": args.rate,
                      "seconds": round(elapsed, 1), "requests_per_second": round(args.total / elapsed, 1),
                      "mean_ms": round(statistics.mean(latencies), 1), "p95_ms": pick(0.95), "p99_ms": pick(0.99),
                      "errors": sum(not r[1] for r in results)}))


if __name__ == "__main__":
    main()
