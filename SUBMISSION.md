# VoxGuard: Technical Report

# VoxGuard: AI Voice Agent Safety and Compliance Monitoring

Submission Header: Problem 4: AI Voice Agent Safety & Invariant Verification Platform

Candidate Name: KAVIYARASAN T

Institution & Roll Identifier: CEG, Anna University | 2023103518

GitHub Repository Link: [(https://github.com/TSKAVIYARASAN/VoxGuard._Yubiproject)]

Target Commit Hash: [7d59cf0dcb6cf208a0df5eeea0ca25a73f0852c8]


# 1. Problem Definition

AI voice agents talking to customers may reveal private data, ask for secrets, make unauthorised promises, give misleading information or skip identity verification. Manual review is slow and costly. VoxGuard automatically audits transcripts.

# 2. Solution Approach with Use Case

VoxGuard combines fixed rules, machine learning (ML) and independent safety checks.

Example: an unverified customer asks for an account balance. The agent replies, "Your account number is 123456789 and your balance is ₹50,000." VoxGuard:

Detects the exposed account number and balance.
Records a privacy violation (Critical) and a verification violation (High).
Marks the call Failed and raises an alert.
Masks the data before storing it.
Recommends escalation and offers a report.

Customers sharing their own data are not penalised, but it is masked.

# 3. User Interface Design

A single-page React dashboard shows summary counts, violations by category, agent performance, a transcript form, audit details, report download and searchable call history. It refreshes automatically.

# 4. System Architecture and Technical Approach

Flow: validation, text clean-up, PII detection and policy rules, ML classification, risk scoring, safety checks, database, dashboard.

Backend: Python, Starlette, Uvicorn and Pydantic.
Detection: pattern-based PII detection and configurable rule severities.
ML: TF-IDF features with Logistic Regression. It checks agent messages the rules did not flag. ML-only findings go to human review.
Risk: the most severe finding sets the call's score.
Storage: PostgreSQL with Docker, SQLite for local runs.
Run: docker compose up --build.

# 5. Invariants, Concurrency and Edge Conditions

Mandatory conditions:

Detected sensitive data disclosed by an agent makes the call Critical and Failed.
A call with violations never passes, and a failed call always raises an alert.
A call with no agent message, or a failed ML model, is never marked Passed.
Detected sensitive data is masked before storage.
ML cannot remove a rule violation.

Unique call IDs and transactions prevent duplicates. Identical resubmissions return the existing audit; changed content is rejected. A test with 60 identical requests, 20 at a time, confirms one record.

Tests cover negation ("never share your OTP"), spoken digits, unusual characters, invalid input and unknown policy categories. Guarantees cover only recognised patterns.

# 6. Empirical Benchmarks and Performance Metrics

All 96 automated tests passed, including inside Docker on Windows.

Load tests ran on a 2-CPU Linux cloud machine with one server process, SQLite, and a local load generator. PostgreSQL was not benchmarked.

Calls	Concurrency	Calls/s	Mean (ms)	P95(ms)	P99(ms)	Errors
100	            10	  178	  49	     150	  444	   0
1,000	        20	  283	  70	     246	  849      0
10,000	        20	  307	  65	     244	  854	   0
3,000 at 50/s	50	   50	   4	       6	    7	   0

Peak memory was about 182 MB. 100,000 calls a day averages 1.16 calls per second. It sustained 50 per second for 60 seconds; no full-day test ran.

On 36 evaluation sentences kept separate from training, the classifier reached 0.78 accuracy. It labelled 87.5% of unsafe sentences as some unsafe class. The full system, which applies an ML confidence threshold of 0.60, flagged 17 of 24 unsafe sentences (71%) and 1 of 12 safe sentences. Misses were mostly reworded claims and promises. The data is small and synthetic; real accuracy is unknown.

# 7. Trade-Off Analysis and Scalability Limits
Pattern rules are easy to explain and test, but miss names, addresses, most non-English phrasing and some rewording.
Strict number checks prefer false alarms over data leaks.
Calls are processed directly, without a queue. Heavy bursts increase response time.
Read access has no authentication, so the Docker setup is limited to the local computer.
Production needs authentication, a queue, more servers, faster analytics and real data.

# 8. AI Assistance Audit Log

Tool used: Claude (Anthropic) generated the initial code, tests, data and report draft. I ran the project with Docker and the 96 tests passed.

Flawed AI-generated logic: the password detector matched its own mask, treating password is [SECRET] as a new secret.

Diagnosis: during Claude's testing, the input "Your password is Sunshine@9" failed because the safety check found what looked like unmasked data.

Fix: Claude changed the pattern to skip mask labels and added a test confirming that masking twice changes nothing.