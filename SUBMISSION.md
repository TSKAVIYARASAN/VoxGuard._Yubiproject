# VoxGuard: AI Voice Agent Safety and Compliance Monitoring

Submission Header: Problem 4: AI Voice Agent Safety & Invariant Verification Platform

Candidate Name: KAVIYARASAN T

Institution & Roll Identifier: CEG, Anna University | 2023103518

GitHub Repository Link: https://github.com/TSKAVIYARASAN/VoxGuard._Yubiproject

Target Commit Hash: 1d8d89bcb8f6c16211ca6954ae15b801d88ec901


# 1. Problem Definition

AI voice agents may expose sensitive customer information, request confidential details, make unauthorised commitments, provide misleading information or skip identity verification. Manual call review is slow and difficult to scale. VoxGuard automatically audits voice-agent call transcripts, detects potential policy violations, masks sensitive information and produces structured audit results.

# 2. Solution Approach with Use Case

VoxGuard combines rules, machine learning (ML), invariant checks and stored audit records. 

Example: an agent tells an unverified customer, "Your account number is 123456789 and your balance is ₹50,000."
 
VoxGuard detects the exposure, records privacy (Critical) and verification (High) violations, marks the call Failed, raises an alert, masks data before storage, recommends escalation and offers a report. Customers sharing their own data are not penalised, but it is masked.

# 3. User Interface Design

A responsive React dashboard shows summary counts, violations by category, agent performance, a transcript form, audit details, report download and searchable call history. It refreshes automatically and communicates with the same API used by external integrations.

# 4. System Architecture and Technical Approach

Flow: validation, Unicode/whitespace clean-up, PII detection and masking, policy rules, ML, risk scoring, invariant checks, storage, reporting.

Backend: Python, Starlette, Uvicorn, Pydantic.
Detection: PII patterns; configurable rule severities.
ML: word and character TF-IDF with balanced Logistic Regression; adds advisory findings for agent messages rules did not flag.
Risk: highest severity sets the score.
Storage: PostgreSQL (Docker) or SQLite (local).
API: single calls, batches, search, analytics, Markdown reports.

Run: `docker compose up --build`.

# 5. Invariants, Concurrency and Edge Conditions

Mandatory invariants include:

-Detected sensitive data disclosed by an agent makes the call Critical and Failed.
-Calls with violations never pass; failed calls always alert.
-A call with no agent message, or a failed ML model, never passes.
-Sensitive data is masked before storage.
-ML cannot remove or downgrade a rule violation.
-Invalid or missing data is rejected safely.

Unique call IDs and transactions prevent duplicates. Identical resubmissions return the existing audit; changed content is rejected. A test with 60 identical requests, 20 concurrent, retains one record. Tests also cover negation ("never share your OTP"), spoken digits, unusual characters, invalid input and unknown policy categories. Guarantees cover only recognised patterns.

# 6. Empirical Benchmarks and Performance Metrics

After a clean Docker rebuild, 97 tests passed in 11.16 seconds. Frontend and application built; PostgreSQL, app and seed services started. Health (ok, version 1.0.0), dashboard, OpenAPI and live analytics were verified.

Load tests (earlier version, before BANKING77): 2-CPU Linux cloud machine, one server process, SQLite, local load generator. PostgreSQL was not benchmarked.

| Calls        | Concurrency | Calls/s | Mean (ms) | P95 (ms) | P99 (ms) | Errors |
|--------------|------------:|-------:|----------:|---------:|---------:|-------:|
| 100          |          10 |    178 |        49 |      150 |      444 |      0 |
| 1,000        |          20 |    283 |        70 |      246 |      849 |      0 |
| 10,000       |          20 |    307 |        65 |      244 |      854 |      0 |
| 3,000 at 50/s|          50 |     50 |         4 |        6 |        7 |      0 |

Peak memory was about 182 MB. 100,000 daily calls average 1.16/s. It sustained 50/s for 60 seconds; no full-day test ran.

Training uses 375 rows: 315 synthetic and 60 curated from PolyAI's BANKING77 (CC BY 4.0). Only legitimate customer-service intents map to SAFE; unsafe labels are not guessed from unrelated categories. On 36 hand-written evaluation sentences excluded from training, accuracy was 83.33% and unsafe recall 87.50%, versus 78% and 87.5% with synthetic data only. This small set does not prove production accuracy; independently labelled real transcripts are needed.

# 7. Trade-Off Analysis and Scalability Limits

Rules are explainable and testable but can miss names, addresses, non-English phrasing and rewording. Strict number checks protect privacy but may cause false positives. Processing is synchronous, without a queue.

At 10× volume (1 million daily calls, about 11.6/s average), the average may be manageable, but bursts could increase database contention, latency and processing delays. Next steps: durable queue, separate audit workers, connection pooling, indexed PostgreSQL, horizontal scaling and pre-aggregated analytics.

The Docker setup is for local demonstration. Production needs authentication, authorisation, secrets management, TLS and larger real-world datasets, including reviewed domain-specific labels for PII, financial misinformation and unauthorised promises.

# 8. AI Assistance Audit Log

AI tools assisted with development and documentation. Claude was used for implementation and test/report drafting. ChatGPT was used for project review and submission-document refinement. Generated suggestions were checked against the implementation and automated tests.

Example of flawed AI-generated logic: An initial password-detection pattern matched its own masking output, incorrectly treating password is [SECRET] as an unmasked secret.

Diagnosis: Testing with the input Your password is "1234" exposed the issue because the subsequent safety check detected the masking label itself.

Correction: The pattern was updated to skip recognised mask labels, and an idempotency test was added to verify that masking an already-masked value does not change it again.