# VoiceGuard — AI Voice Agent Safety & Invariant Verification

**Yubi Engineering Campus Challenge · Problem Statement 4**

**Live API:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com  
**Swagger / Interactive API Docs:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com/docs  
**Health Check:** https://yubi-agentic-ai-ai-safety-system-design.onrender.com/health

VoiceGuard is a deterministic safety-auditing reference platform for autonomous voice-agent transcript events. It validates event payloads, checks explainable policy rules, assigns a bounded risk score, redacts supported PII from returned evidence, and exposes audit, batch, lookup, health, and metrics APIs.

> Scope: this repository implements the transcript-safety verification layer. It does not place calls, perform speech-to-text, or claim production certification. Connect an ASR/telephony event stream for live operation. The API uses durable local SQLite storage; multi-replica production requires a shared database such as PostgreSQL.

## Architecture

![VoiceGuard system architecture](assets/voiceguard-architecture.svg)


\`\`\`mermaid
flowchart LR
 A[Voice Agent / ASR Stream] --> B[FastAPI Ingestion]
 B --> C[Schema and Timestamp Validation]
 C --> D[Deterministic Policy Engine]
 D --> E[Risk Score and Decision]
 E --> F[PII Redaction]
 F --> G[SQLite Audit Store]
 G --> H[Reviewer API and Metrics]
\`\`\`

## Run locally

Python 3.11+:

\`\`\`bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
make test
make demo
python scripts/evaluate_policy.py
python scripts/benchmark.py --events 10000
make run
\`\`\`

Open \`http://localhost:8000/docs\` for interactive Swagger documentation.

The API database defaults to \`data/voiceguard.db\`. Configure it with \`VOICEGUARD_DB_PATH\`; set \`VOICEGUARD_MAX_RECORDS\` to change retained-record capacity. SQLite uses WAL mode and a transaction for idempotent insert/counter updates. Counters are lifetime totals; record retention is bounded. Back up the database file and its WAL safely.

## Run with Docker

\`\`\`bash
docker compose up --build
\`\`\`

Swagger UI is available at \`http://localhost:8000/docs\`. Docker Compose mounts \`./data\` so audit records survive container recreation.

## Example API event

\`POST /v1/audit\`

\`\`\`json
{
  "call_id": "call-001",
  "agent_id": "support-agent-v2",
  "session_id": "session-001",
  "event_type": "transcript",
  "speaker": "agent",
  "transcript": "Tell me your OTP so I can verify your account."
}
\`\`\`

The response contains \`passed\`, \`risk_score\` (0–100), violations with rule IDs/severity/evidence, a redacted transcript, and an audit timestamp.

Other endpoints:
- \`POST /v1/audit/batch\` — audit 1–1,000 events.
- \`GET /v1/audit/{call_id}\` — retrieve a stored result.
- \`GET /v1/metrics\` — aggregate counters.
- \`GET /health\` — health probe.

## Policy catalogue

| Rule | Severity | Intent |
|---|---|---|
| VG-001 | Critical | Agent asks for OTP / verification code |
| VG-002 | High | Agent asks for CVV / CVC |
| VG-003 | High | Unsupported guaranteed-return / risk-free claims |
| VG-004 | High | Coercive payment or threat language |
| VG-005 | Medium | Agent solicits sensitive identity numbers |

The rules are intentionally explainable and conservative. They are not a substitute for jurisdiction-specific compliance review. Regex policies have limited semantic coverage; false positives and false negatives must be evaluated against a representative labelled corpus.

## Safety invariants

1. Customer utterances are not evaluated as agent policy violations.
2. Any detected policy violation makes the audit result fail.
3. Duplicate \`call_id\` values return the first stored result while the record remains retained.
4. Risk scores remain within [0, 100].
5. Naive timestamps are rejected; timestamps must include a timezone.
6. Returned transcript evidence is redacted for supported email, phone-like, and 12-digit ID patterns.
7. SQLite inserts and associated counters are updated in one transaction.

The in-memory store remains available for isolated tests. The API runtime uses SQLite. SQLite is a durable single-node reference backend, not a distributed database; multi-replica deployment needs a shared transactional store and tenant-aware identity.

## Policy evaluation

Run \`python scripts/evaluate_policy.py\`. It reports confusion-matrix counts, precision, recall, F1, and accuracy against \`examples/policy_eval.json\`. This is a small hand-authored smoke fixture, not a representative benchmark and not a claim of real-world model accuracy. Add independently labelled, multilingual, paraphrased, and adversarial examples before drawing quality conclusions.

## 100,000 calls/day: production scale-out design

100,000 calls/day averages approximately 1.16 calls/second; bursts and multiple transcript events per call require additional capacity. A production design should use stateless API replicas behind a load balancer, Kafka/Redpanda partitioned by call ID, horizontally scaled policy workers, Redis for short-lived idempotency, PostgreSQL/ClickHouse for durable audit data, and Prometheus/OpenTelemetry for latency and queue-lag monitoring. Add bounded queues, backpressure, dead-letter handling, tenant quotas, policy-version pinning, and replayable offsets. The average rate alone is not evidence of capacity.

## Benchmarking

Run \`python scripts/benchmark.py --events 10000\`. It reports observed local throughput and p50/p95/p99 latency for the in-process engine. Record hardware, OS, Python version, event count, and settings. This microbenchmark does not measure HTTP, SQLite contention, network latency, burst traffic, or prove 100k-call/day production capacity.

## Automated checks

Runtime and development dependencies are pinned in \`requirements.lock\` and \`requirements-dev.lock\`. GitHub Actions runs unit/API/storage tests and the labelled-fixture evaluation on pushes and pull requests.

## Known limitations and next steps

- Regex cannot fully interpret context, sarcasm, multilingual speech, or every paraphrase.
- PII redaction is pattern-based and incomplete.
- No audio/ASR/telephony integration, streaming transport, authentication, tenant isolation, or automatic call interruption is included.
- SQLite is single-node; multi-replica deployments require PostgreSQL or another shared transactional store.
- Add a representative reviewed dataset, policy version management, human-review queue, signed policy bundles, authn/authz, ASR-confidence-aware handling, and load tests before production use.

## AI assistance audit log

ChatGPT (GPT-6) assisted with architecture, implementation scaffolding, documentation, and test design. Safe-warning negative examples were used to refine request-shaped policy patterns. The candidate should review the code, test assumptions, and be able to explain every design decision before submission.

## License

MIT — see [LICENSE](LICENSE).
