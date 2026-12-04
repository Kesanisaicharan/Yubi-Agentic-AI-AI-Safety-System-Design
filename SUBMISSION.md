# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Kesani Sai Charan  
**Institution & Roll Identifier:** VIT University | [ADD YOUR VIT ROLL NUMBER]  
**GitHub Repository Link:** https://github.com/Kesanisaicharan/Yubi-Agentic-AI-AI-Safety-System-Design  
**Target Commit Hash (frozen, CI-tested code snapshot):** `5b644299f100d65e81560545504a50eb1ac21c3d`

## 1. Problem Definition
Autonomous voice agents can produce unsafe, coercive, privacy-invasive, or financially misleading responses at scale. The challenge is to continuously audit agent events and identify policy breaches with deterministic evidence and measurable invariants. The Yubi brief specifies a target workload of 100,000 daily calls.

## 2. Solution Approach with Use Case
VoiceGuard accepts structured transcript events from an agent/ASR integration. It validates event structure and timezone-aware timestamps, evaluates deterministic policy rules, calculates a bounded risk score, redacts supported PII from returned evidence, and stores an idempotent audit result. Reviewers can inspect individual results, submit batches, and monitor aggregate metrics. A production orchestrator can consume `passed=false` and interrupt or escalate a call.

The enforcement path uses transparent rules rather than relying solely on an LLM. This favors reproducibility and explainability; the trade-off is reduced semantic coverage, requiring labelled-corpus testing and later hybrid evaluation.

## 3. User Interface Design
The reference implementation exposes OpenAPI/Swagger UI at `/docs`; no custom frontend is included. The API can be integrated into an agent-operations dashboard.

## 4. System Architecture & Technical Approach
Python 3.11, FastAPI, Pydantic v2, and a modular policy engine are used. Rules are compiled regular expressions with stable rule IDs, severity, and evidence. Risk score is the sum of severity weights capped at 100. A thread-safe bounded in-memory store provides local idempotency by `call_id`. PII patterns redact email, phone-like values, and 12-digit identifiers in returned transcript evidence.

## 5. Invariants, Concurrency & Edge Conditions
Customer utterances are excluded from agent policy evaluation; detected violations cannot pass; risk scores remain in [0,100]; repeated call IDs return the first result while retained; naive timestamps are rejected; batch size is bounded to 1,000. Tests cover safe OTP warnings, unsafe OTP requests, CVV/financial claims, speaker separation, PII, duplicate delivery, invalid timestamps, bounded retention, risk capping, and concurrent duplicate delivery. A lock makes the in-process check-and-insert atomic. Multi-process consistency requires a shared store and is not claimed by this prototype.

## 6. Empirical Benchmarks & Performance Metrics
A local benchmark script reports events/second and p50/p95/p99 latency for a configurable synthetic workload. Results must be generated on the evaluator's machine and reported with CPU, RAM, OS, Python version, event count, and workload settings. No unmeasured performance figures are claimed.

## 7. Trade-Off Analysis & Scalability Limits
Regex policies are fast and explainable but have limited semantic coverage. The in-memory store avoids setup overhead but loses records on restart and cannot coordinate replicas. At 10× scale, move ingestion to Kafka/Redpanda partitioned by call ID, use stateless workers, Redis idempotency, and a durable PostgreSQL/ClickHouse audit store. Add bounded backpressure, dead-letter queues, policy versioning, tenant quotas, and observability.

## 8. AI Assistance Audit Log
ChatGPT (GPT-6) assisted with architecture, implementation scaffolding, documentation, and test design. An initial matching approach could flag safe warnings mentioning OTP or CVV. This was diagnosed using negative examples and corrected by matching request-shaped phrases and adding regression tests. All AI-generated code and policy assumptions must be reviewed and tested by the candidate before final defence.
