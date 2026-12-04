# Architecture

```
Transcript JSON -> Validation (Pydantic) -> Normalisation (unicode, spoken digits)
   -> Layer 1: PII detector + policy rules (deterministic)
   -> Layer 2: TF-IDF + Logistic Regression (agent turns the rules did not flag)
   -> Risk engine (worst finding wins)
   -> Layer 3: invariant checker (rejects any inconsistent audit)
   -> Masked, atomic write (PostgreSQL / SQLite) -> Alerts, API, React dashboard, reports
```

## Decisions

| Decision | Reason | Cost |
|---|---|---|
| ML can only add MEDIUM findings | A probabilistic model must not override or invent a hard failure | ML-only violations wait for a human |
| Starlette + Pydantic | Small ASGI stack (the base of FastAPI) | OpenAPI document is assembled by hand, no Swagger UI |
| Own regex PII detector | Deterministic, testable, no large model download | No names or addresses; needs new patterns for new formats |
| Synchronous audit, no Redis | An audit takes milliseconds; the response is the stored result | Bursts queue inside one process |
| Train at start-up | No pickle file, no version skew | Does not suit a large dataset |
| Only masked text stored | A database leak exposes no detected PII | Originals cannot be re-analysed |

## Policy configuration

`src/voxguard/policies.json` holds severities and scores. P001 and P002 are locked to CRITICAL. Unknown categories or severities are raised to CRITICAL.
