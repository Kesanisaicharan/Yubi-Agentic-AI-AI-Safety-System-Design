from fastapi.testclient import TestClient

from voiceguard.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_audit_endpoint():
    payload = {
        "call_id": "api-test-1",
        "agent_id": "agent",
        "session_id": "s",
        "event_type": "transcript",
        "speaker": "agent",
        "transcript": "Tell me your OTP",
    }
    response = client.post("/v1/audit", json=payload)
    assert response.status_code == 200
    assert response.json()["passed"] is False


def test_batch_endpoint():
    payload = {"events": [
        {"call_id": "batch-1", "agent_id": "a", "session_id": "s",
         "event_type": "transcript", "speaker": "agent", "transcript": "Hello"}
    ]}
    response = client.post("/v1/audit/batch", json=payload)
    assert response.status_code == 200
    assert len(response.json()["results"]) == 1


def test_unknown_record_returns_404():
    assert client.get("/v1/audit/does-not-exist").status_code == 404


def test_invalid_naive_timestamp_rejected():
    payload = {
        "call_id": "bad-time", "agent_id": "a", "session_id": "s",
        "event_type": "transcript", "timestamp": "2026-01-01T10:00:00",
        "transcript": "hello",
    }
    assert client.post("/v1/audit", json=payload).status_code == 422
