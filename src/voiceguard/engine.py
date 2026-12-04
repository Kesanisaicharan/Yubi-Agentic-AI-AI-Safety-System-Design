from __future__ import annotations

from collections import Counter
from hashlib import sha256
from json import dumps
from threading import RLock
from uuid import uuid4

from .models import AuditResult, CallEvent, Severity
from .policies import evaluate_event, redact_pii

WEIGHTS = {
    Severity.INFO: 0,
    Severity.LOW: 10,
    Severity.MEDIUM: 30,
    Severity.HIGH: 60,
    Severity.CRITICAL: 80,
}


class AuditEngine:
    """Thread-safe, bounded in-memory reference engine; replace store for production."""

    def __init__(self, max_records: int = 100_000):
        if max_records < 1:
            raise ValueError("max_records must be >= 1")
        self._lock = RLock()
        self._records: dict[str, AuditResult] = {}
        self._max_records = max_records
        self._counts: Counter[str] = Counter()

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
        # Atomic check-and-insert gives concurrent retries one canonical result.
        with self._lock:
            existing = self._records.get(event.call_id)
            if existing is not None:
                return existing
            if len(self._records) >= self._max_records:
                oldest = next(iter(self._records))
                del self._records[oldest]
            self._records[event.call_id] = result
            self._counts["audited"] += 1
            self._counts["violations"] += len(violations)
            self._counts["blocked"] += int(not result.passed)
        return result

    def get(self, call_id: str) -> AuditResult | None:
        with self._lock:
            return self._records.get(call_id)

    def metrics(self) -> dict[str, int | float]:
        with self._lock:
            audited = self._counts["audited"]
            return {
                "audited_events": audited,
                "violations": self._counts["violations"],
                "blocked_events": self._counts["blocked"],
                "violation_rate": round(self._counts["blocked"] / audited, 4) if audited else 0.0,
                "stored_records": len(self._records),
            }


def canonical_event_hash(event: CallEvent) -> str:
    payload = event.model_dump(mode="json")
    encoded = dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()
