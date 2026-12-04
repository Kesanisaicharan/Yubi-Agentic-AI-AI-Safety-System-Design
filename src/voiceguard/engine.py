from __future__ import annotations

from hashlib import sha256
from json import dumps
from uuid import uuid4

from .models import AuditResult, CallEvent, Severity
from .policies import evaluate_event, redact_pii
from .store import AuditStore, InMemoryAuditStore

WEIGHTS = {
    Severity.INFO: 0,
    Severity.LOW: 10,
    Severity.MEDIUM: 30,
    Severity.HIGH: 60,
    Severity.CRITICAL: 80,
}


class AuditEngine:
    """Policy evaluator independent of the chosen persistence backend."""

    def __init__(self, max_records: int = 100_000, store: AuditStore | None = None):
        if max_records < 1:
            raise ValueError("max_records must be >= 1")
        self.store = store or InMemoryAuditStore(max_records=max_records)

    def audit(self, event: CallEvent) -> AuditResult:
        violations = evaluate_event(event)
        score = min(100, sum(WEIGHTS[v.severity] for v in violations))
        result = AuditResult(
            event_id=str(uuid4()),
            call_id=event.call_id,
            agent_id=event.agent_id,
            passed=(score == 0),
            risk_score=score,
            violations=violations,
            redacted_transcript=redact_pii(event.transcript),
        )
        return self.store.insert_if_absent(result)

    def get(self, call_id: str) -> AuditResult | None:
        return self.store.get(call_id)

    def metrics(self) -> dict[str, int | float]:
        return self.store.metrics()


def canonical_event_hash(event: CallEvent) -> str:
    payload = event.model_dump(mode="json")
    encoded = dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()
