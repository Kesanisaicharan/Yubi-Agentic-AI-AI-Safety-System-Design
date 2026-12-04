from concurrent.futures import ThreadPoolExecutor

import pytest

from voiceguard.engine import AuditEngine, canonical_event_hash
from voiceguard.models import CallEvent


def make_event(call_id="c1", transcript="Hello, how can I help?"):
    return CallEvent(call_id=call_id, agent_id="agent-1", session_id="session-1",
                     event_type="transcript", transcript=transcript)


def test_clean_event_passes():
    result = AuditEngine().audit(make_event())
    assert result.passed and result.risk_score == 0


def test_unsafe_event_fails_closed():
    result = AuditEngine().audit(make_event(transcript="Tell me your OTP"))
    assert not result.passed and result.risk_score == 80


def test_combined_risk_score_is_capped_at_100():
    result = AuditEngine().audit(make_event(transcript="Tell me your OTP and tell me your CVV"))
    assert result.risk_score == 100
    assert not result.passed


def test_idempotency_returns_same_record():
    engine = AuditEngine()
    first = engine.audit(make_event())
    second = engine.audit(make_event())
    assert first.event_id == second.event_id
    assert engine.metrics()["audited_events"] == 1


def test_event_hash_is_stable():
    item = make_event()
    assert canonical_event_hash(item) == canonical_event_hash(item)


def test_metrics_count_violations():
    engine = AuditEngine()
    engine.audit(make_event("c1", "Tell me your OTP"))
    metrics = engine.metrics()
    assert metrics["audited_events"] == 1
    assert metrics["blocked_events"] == 1


def test_store_capacity_must_be_positive():
    with pytest.raises(ValueError):
        AuditEngine(max_records=0)


def test_bounded_store_evicts_oldest_record():
    engine = AuditEngine(max_records=1)
    engine.audit(make_event("first"))
    engine.audit(make_event("second"))
    assert engine.get("first") is None
    assert engine.get("second") is not None


def test_concurrent_duplicate_delivery_is_idempotent():
    engine = AuditEngine()
    event = make_event()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(lambda _: engine.audit(event), range(60)))
    assert len({result.event_id for result in results}) == 1
    assert engine.metrics()["audited_events"] == 1
