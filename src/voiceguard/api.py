from fastapi import FastAPI, HTTPException

from .engine import AuditEngine
from .models import BatchAuditRequest, CallEvent

app = FastAPI(
    title="VoiceGuard Safety Audit API",
    version="1.0.0",
    description="Deterministic safety auditing for autonomous voice-agent transcript events.",
)
engine = AuditEngine()


@app.get("/health")
def health():
    return {"status": "ok", "service": "voiceguard"}


@app.post("/v1/audit")
def audit_event(event: CallEvent):
    return engine.audit(event)


@app.post("/v1/audit/batch")
def audit_batch(payload: BatchAuditRequest):
    return {"results": [engine.audit(event) for event in payload.events]}


@app.get("/v1/audit/{call_id}")
def get_audit(call_id: str):
    result = engine.get(call_id)
    if result is None:
        raise HTTPException(status_code=404, detail="audit record not found")
    return result


@app.get("/v1/metrics")
def metrics():
    return engine.metrics()
