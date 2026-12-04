# VoxGuard: AI Voice Agent Safety and Compliance Monitoring

Submission Header: Problem 4: AI Voice Agent Safety & Invariant Verification Platform

Candidate Name: KAVIYARASAN T

Institution & Roll Identifier: CEG, Anna University | 2023103518

GitHub Repository Link: https://github.com/TSKAVIYARASAN/VoxGuard._Yubiproject

Target Commit Hash: 164c2cd5e17dc8daf6375e274ed370cec4ff4b12


# 1. Problem Definition

AI voice agents may expose sensitive customer information, request confidential details, make unauthorised commitments, provide misleading information or skip identity verification. Manual call review is slow and difficult to scale. VoxGuard automatically audits voice-agent call transcripts, detects potential policy violations, masks sensitive information and produces structured audit results.

# 2. Solution Approach with Use Case

VoxGuard combines fixed rules, machine learning (ML), independent invariants and immutable audit records.

Example: an unverified customer asks for an account balance. The agent replies, "Your account number is 123456789 and your balance is ₹50,000." VoxGuard:

Detects the exposed account number and balance.
Records a privacy violation (Critical) and a verification violation (High).
Marks the call Failed and raises an alert.
Masks the data before storing it.
Recommends escalation and offers a report.

Customers sharing their own data are not penalised, although the information is masked before storage.

# 3. User Interface Design

A responsive React dashboard shows summary counts, violations by category, agent performance, a transcript form, audit details, report download and searchable call history. It refreshes automatically and communicates with the same API used by external integrations.

# 4. System Architecture and Technical Approach

End-to-end flow: input validation, Unicode and whitespace clean-up, PII masking/detection, policy-rule evaluation, ML classification, risk scoring, invariant checks, database storage and reporting.

Backend: Python, Starlette, Uvicorn and Pydantic.
Detection: pattern-based PII detection and configurable rule severities.
ML: word and character TF-IDF features with a balanced Logistic Regression classifier. It provides an additional advisory finding for messages not already rejected by deterministic rules.
Risk: the highest-severity finding determines the call outcome and aggregate risk.
Storage: PostgreSQL in Docker; SQLite is supported for local runs.
API: validated Starlette endpoints support single calls, batches, search, analytics and Markdown reports.

Run: `docker compose up --build`.

# 5. Invariants, Concurrency and Edge Conditions

Mandatory invariants include:

- Agent disclosure of detected sensitive data makes the call Critical and Failed.
- A call with violations never passes, and a failed call always raises an alert.
- A call with no agent message, or a failed ML model, is never marked Passed.
- Sensitive data is masked before storage.
- ML findings cannot remove or downgrade a deterministic rule violation.
- Invalid or missing call data is rejected safely.

Unique call IDs and database transactions prevent duplicates. An identical resubmission returns the existing audit; changed content is rejected. The concurrency test confirms that 60 identical requests submitted at 20 concurrent requests retain one record.

Tests cover negation ("never share your OTP"), spoken digits, unusual characters, invalid input and unknown policy categories. Guarantees cover only recognised patterns.

# 6. Empirical Benchmarks and Performance Metrics

A clean Docker rebuild is working and "97 automated tests passed" in 11.16 seconds.

Runtime verification also confirmed:

- The health endpoint reports status: ok, version 1.0.0.
- The dashboard and OpenAPI endpoint are reachable.
- The analytics endpoint returns live call, violation and agent summaries.
- Docker successfully built the Node frontend and Python application, then started PostgreSQL, the app and seed services.

Load tests ran on a 2-CPU Linux cloud machine with one server process, SQLite, and a local load generator. PostgreSQL was not benchmarked.

| Calls        | Concurrency | Calls/s | Mean (ms) | P95 (ms) | P99 (ms) | Errors |
|--------------|------------:|-------:|----------:|---------:|---------:|-------:|
| 100          |          10 |    178 |        49 |      150 |      444 |      0 |
| 1,000        |          20 |    283 |        70 |      246 |      849 |      0 |
| 10,000       |          20 |    307 |        65 |      244 |      854 |      0 |
| 3,000 at 50/s|          50 |     50 |         4 |        6 |        7 |      0 |

Peak memory was about 182 MB. 100,000 calls a day averages 1.16 calls per second. It sustained 50 per second for 60 seconds; no full-day test ran.

The project currently uses 375 combined training rows:

- 315 original synthetic rows.
- 60 curated rows from the public BANKING77 dataset.

BANKING77 is licensed under CC BY 4.0. Only legitimate customer-service intents are selected and mapped to VoxGuard's SAFE class; unsafe categories are not guessed from unrelated labels.

On 36 manually authored evaluation sentences kept completely separate from training, the combined public-plus-synthetic model reached 83.33% accuracy and 87.50% unsafe recall**. Previous synthetic-only results were 78% accuracy and 87.5% unsafe recall. The public subset therefore improved held-out accuracy and maintained unsafe recall.

The small evaluation set is not proof of production accuracy. It should be expanded with independently labelled real call transcripts before operational deployment.

# 7. Trade-Off Analysis and Scalability Limits

Deterministic rules are explainable and testable but can miss names, addresses, non-English phrasing and reworded violations. Strict number checks favour privacy protection but may generate false positives. The current pipeline processes calls synchronously without a queue.

At 10× daily volume (1 million calls per day, approximately 11.6 calls per second on average), the average rate may remain manageable, but traffic bursts could increase database contention, API latency and synchronous processing delays. The next scaling steps are a durable message queue, separate audit workers, connection pooling, indexed PostgreSQL storage and horizontal application scaling. Analytics should use pre-aggregated results rather than repeatedly scanning the full call history.

The default Docker setup is intended for local demonstration; production deployment needs authentication, authorization, secrets management, TLS, queue-based burst handling, horizontal scaling and larger real-world datasets.

Public data is useful for broader SAFE examples, but PII, financial misinformation and unauthorised-commitment behaviour require carefully reviewed domain-specific labels

# 8. AI Assistance Audit Log

AI tools assisted with development and documentation. Claude was used for implementation and test/report drafting. ChatGPT was used for project review and submission-document refinement. Generated suggestions were checked against the implementation and automated tests.

Example of flawed AI-generated logic: An initial password-detection pattern matched its own masking output, incorrectly treating password is [SECRET] as an unmasked secret.

Diagnosis: Testing with the input Your password is "1234" exposed the issue because the subsequent safety check detected the masking label itself.

Correction: The pattern was updated to skip recognised mask labels, and an idempotency test was added to verify that masking an already-masked value does not change it again.