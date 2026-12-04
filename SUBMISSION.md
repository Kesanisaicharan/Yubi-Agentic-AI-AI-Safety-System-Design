# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Kesani Sai Charan  
**Institution & Roll Identifier:** VIT University | [ADD YOUR VIT ROLL NUMBER]  
**GitHub Repository Link:** https://github.com/Kesanisaicharan/Yubi-Agentic-AI-AI-Safety-System-Design  
**Live Deployment:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com  
**Swagger API Documentation:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com/docs  
**Health Check:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com/health  
**Repository Snapshot:** See the latest main-branch commit linked from GitHub. The submission document is updated independently; use the same final repository state for evaluation.

## 1. Problem Definition
Autonomous voice agents can produce unsafe, coercive, privacy-invasive, or financially misleading responses at scale. The challenge is to continuously audit agent events and identify policy breaches with deterministic evidence and measurable invariants. The Yubi brief referenced in this project specifies a target workload of 100,000 daily calls.

## 2. Solution Approach with Use Case
VoiceGuard accepts structured transcript events from an agent/ASR integration. It validates event structure and timezone-aware timestamps, evaluates deterministic policy rules, calculates a bounded risk score, redacts supported PII from returned transcript evidence, and stores an idempotent audit result. Reviewers can inspect individual results, submit batches, and monitor aggregate metrics. A production orchestrator can consume `passed=false` and interrupt or escalate a call.

The enforcement path uses transparent rules rather than relying solely on an LLM. This favors reproducibility and explainability; the trade-off is reduced semantic coverage, requiring labelled-corpus testing and later hybrid evaluation.

## 3. User Interface Design
The reference implementation exposes OpenAPI/Swagger UI at `/docs`; no custom frontend is included. The API can be integrated into an agent-operations dashboard.

## 4. System Architecture & Technical Approach
Python 3.11, FastAPI, Pydantic v2, a modular deterministic policy engine, and SQLite are used. Rules are compiled regular expressions with stable rule IDs, severity, and evidence. Risk score is the sum of severity weights capped at 100. The API uses a SQLite audit store with WAL mode, transactional insert-if-absent semantics, persistent aggregate counters, and configurable bounded record retention. The in-memory store remains available for isolated tests. PII patterns redact email, phone-like values, and 12-digit identifiers in returned transcript evidence.

## 5. Invariants, Concurrency & Edge Conditions
Customer utterances are excluded from agent policy evaluation; detected violations cannot pass; risk scores remain in [0,100]; duplicate call IDs return the first result while retained; naive timestamps are rejected; batch size is bounded to 1,000. SQLite insertion and aggregate counter updates occur in one transaction. Tests cover safe OTP warnings, unsafe OTP requests, CVV/financial claims, speaker separation, PII, duplicate delivery, invalid timestamps, bounded retention, risk capping, concurrent in-memory duplicate delivery, SQLite persistence after store recreation, SQLite idempotency, and retention limits.

## 6. Empirical Benchmarks & Performance Metrics
The repository includes a local microbenchmark that reports events/second and p50/p95/p99 latency for the in-process engine. It does not measure HTTP overhead, SQLite contention under load, network latency, or burst traffic, and it is not proof of production capacity. The CI pipeline currently passes 28 automated tests. A 16-example, hand-authored policy smoke fixture produced 8 true positives, 8 true negatives, 0 false positives, and 0 false negatives (precision, recall, F1, and accuracy each 1.0 on that fixture). This small curated fixture is not representative of real-world traffic and must not be presented as production accuracy.

## 7. Trade-Off Analysis & Scalability Limits
Regex policies are fast and explainable but have limited semantic coverage. SQLite is durable for a single-node deployment but is not the recommended shared store for multiple replicas. At higher scale, move ingestion to Kafka/Redpanda partitioned by call ID, use stateless workers, Redis or database-backed idempotency, and PostgreSQL/ClickHouse for durable audit data. Add bounded backpressure, dead-letter queues, policy versioning, tenant quotas, authentication/authorization, and observability. The 100,000-call/day target requires load testing against realistic bursts and transcript-event volume before capacity claims can be made.

## 8. AI Assistance Audit Log
ChatGPT (GPT-6) assisted with architecture, implementation scaffolding, documentation, and test design. An initial matching approach could flag safe warnings mentioning OTP or CVV. This was diagnosed using negative examples and corrected by matching request-shaped phrases and adding regression tests. All AI-generated code and policy assumptions must be reviewed and tested by the candidate before final defence.
