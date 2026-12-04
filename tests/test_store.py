from voiceguard.engine import AuditEngine
from voiceguard.models import CallEvent
from voiceguard.store import SQLiteAuditStore


def make_event(call_id="persist-1", transcript="Tell me your OTP"):
    return CallEvent(call_id=call_id, agent_id="agent", session_id="s1",
                     event_type="transcript", transcript=transcript)


def test_sqlite_record_survives_store_recreation(tmp_path):
    db = str(tmp_path / "audit.db")
    first_engine = AuditEngine(store=SQLiteAuditStore(db))
    first = first_engine.audit(make_event())

    second_engine = AuditEngine(store=SQLiteAuditStore(db))
    restored = second_engine.get("persist-1")

    assert restored is not None
    assert restored.event_id == first.event_id
    assert restored.risk_score == 80


def test_sqlite_idempotency_is_atomic_and_metrics_are_persistent(tmp_path):
    db = str(tmp_path / "audit.db")
    engine = AuditEngine(store=SQLiteAuditStore(db))
    first = engine.audit(make_event())
    duplicate = engine.audit(make_event())

    assert duplicate.event_id == first.event_id
    assert engine.metrics()["audited_events"] == 1
    assert engine.metrics()["blocked_events"] == 1


def test_sqlite_store_bounds_retention(tmp_path):
    store = SQLiteAuditStore(str(tmp_path / "audit.db"), max_records=1)
    engine = AuditEngine(store=store)
    engine.audit(make_event("first", "hello"))
    engine.audit(make_event("second", "hello"))

    assert engine.get("first") is None
    assert engine.get("second") is not None
    assert engine.metrics()["audited_events"] == 2
    assert engine.metrics()["stored_records"] == 1
