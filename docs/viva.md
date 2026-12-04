# Viva preparation (check each answer against the code before using it)

1. **Why Starlette, not Flask or FastAPI?** ASGI and a thin layer over the same base as FastAPI; Pydantic gives validation. FastAPI would add automatic docs; switching mainly changes `api.py`.
2. **Why Logistic Regression?** Fast, reproducible, small-data friendly, gives a confidence value.
3. **Why rules plus ML?** Rules guarantee behaviour for known risks; ML catches some paraphrases.
4. **False negatives?** Layered checks, spoken-digit and unicode normalisation, unknown numbers go to review. They are reduced, not eliminated: see the measured misses.
5. **Concurrency?** Audits run in a thread pool; each thread has its own database connection.
6. **Duplicates?** Primary key plus `ON CONFLICT DO NOTHING` in one transaction; a keyed hash tells a retry (200) from a conflict (409).
7. **Scaling?** Run several app replicas on PostgreSQL behind a load balancer, add a queue, partition by date, cache analytics.
8. **Classifier metrics?** Per-class precision and recall and a confusion matrix on a separate hand-written set (`scripts/smoke.py`).
9. **Model failure?** The audit is marked degraded and can never be PASSED.
10. **PII in logs?** Logs carry call ID, counts and error type only; validation errors do not echo input; access logs are off.
