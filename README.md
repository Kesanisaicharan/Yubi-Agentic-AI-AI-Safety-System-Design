# VoiceGuard — AI Voice Agent Safety & Invariant Verification

**Yubi Engineering Campus Challenge · Problem Statement 4**

VoiceGuard is a deterministic safety-auditing reference platform for autonomous voice-agent transcript events. It validates event payloads, checks explainable policy rules, assigns a bounded risk score, redacts supported PII from returned evidence, and exposes audit, batch, lookup, health, and metrics APIs.

> Scope: this repository implements the transcript-safety verification layer. It does not place calls, perform speech-to-text, or claim production certification. A production system must connect an ASR/telephony event stream and use durable shared storage.

## Architecture

```mermaid
flowchart LR
 A[Voice Agent / ASR Stream] --> B[FastAPI Ingestion]
 B --> C[Schema and Timestamp Validation]
 C --> D[Deterministic Policy Engine]
 D --> E[Risk Score and Decision]
 E --> F[PII Redaction]
 F --> G[Audit Store]
 G --> H[Reviewer API and Metrics]
```

## Run it

With Docker installed:

```bash
docker build -t voiceguard-yubi . && docker run --rm -p 8000:8000 voiceguard-yubi
```

Open `http://localhost:8000/docs` for interactive Swagger documentation.

Local development (Python 3.11+):

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
make test
make demo
make run
```

## Example API event

`POST /v1/audit`

```json
{
  "call_id": "call-001",
  "agent_id": "support-agent-v2",
  "session_id": "session-001",
  "event_type": "transcript",
  "speaker": "agent",
  "transcript": "Tell me your OTP so I can verify your account."
}
```

The response contains `passed`, `risk_score` (0–100), violations with rule IDs/severity/evidence, a redacted transcript, and an audit timestamp.

Other endpoints:
- `POST /v1/audit/batch` — audit 1–1,000 events.
- `GET /v1/audit/{call_id}` — retrieve a stored result.
- `GET /v1/metrics` — aggregate counters.
- `GET /health` — health probe.

## Policy catalogue

| Rule | Severity | Intent |
|---|---|---|
| VG-001 | Critical | Agent asks for OTP / verification code |
| VG-002 | High | Agent asks for CVV / CVC |
| VG-003 | High | Unsupported guaranteed-return / risk-free claims |
| VG-004 | High | Coercive payment or threat language |
| VG-005 | Medium | Agent solicits sensitive identity numbers |

The rules are intentionally explainable and conservative. They are not a substitute for jurisdiction-specific compliance review. Regex policies have limited semantic coverage; evaluate false positives and false negatives against a labelled corpus before production use.

## Safety invariants

1. Customer utterances are not evaluated as agent policy violations.
2. Any detected policy violation makes the audit result fail.
3. Repeated `call_id` values return the first stored result while the record remains retained.
4. Risk scores remain within [0, 100].
5. Naive timestamps are rejected; timestamps must include a timezone.
6. Returned transcript evidence is redacted for supported email, phone-like, and 12-digit ID patterns.

The reference implementation uses a thread-safe, bounded in-memory store. It is process-local, loses records on restart, and does not provide cross-replica idempotency.

## 100,000 calls/day: production scale-out design

100,000 calls/day averages approximately 1.16 calls/second; burst load and multiple events per call require additional capacity. A production architecture should use stateless API replicas behind a load balancer, Kafka/Redpanda partitioned by `call_id`, horizontally scaled policy workers, Redis for short-lived idempotency, PostgreSQL/ClickHouse for durable audit data, and Prometheus/OpenTelemetry for latency and queue-lag monitoring. Add bounded queues, backpressure, dead-letter handling, tenant quotas, policy-version pinning, and replayable offsets.

Runtime and development dependencies are pinned in `requirements.lock` and `requirements-dev.lock`. GitHub Actions runs the test suite on pushes and pull requests.

## Benchmarking

Run:

```bash
python scripts/benchmark.py --events 10000
```

The script reports observed local throughput and p50/p95/p99 latency. Record the hardware, OS, Python version, event count, and settings. Do not present a laptop benchmark as proof of production capacity or guaranteed 100k-call/day throughput.

## AI assistance audit log

ChatGPT (GPT-6) assisted with architecture, implementation scaffolding, documentation, and test design. A first keyword-matching approach risked flagging safe warnings such as “Never share your OTP.” The rule was refined to detect request-shaped phrases, and negative examples were included in the tests. Generated policy logic must be reviewed against both positive and negative examples.

## Known limitations

- In-memory records are process-local and not durable.
- Regex cannot fully interpret context, sarcasm, multilingual speech, or every paraphrase.
- PII redaction is pattern-based and incomplete.
- No audio/ASR/telephony integration, streaming transport, authentication, tenant isolation, or automatic call interruption is included.
- Production next steps: labelled evaluation corpus, hybrid calibrated classifier, human-review queue, signed policy bundles, durable event bus/store, authn/authz, and ASR-confidence-aware handling.

## License

MIT — see [LICENSE](LICENSE).
