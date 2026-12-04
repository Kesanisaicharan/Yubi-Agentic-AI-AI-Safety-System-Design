from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CallEvent(BaseModel):
    call_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)
    event_type: str = Field(min_length=1, max_length=64)
    speaker: str = Field(default="agent", max_length=32)
    transcript: str = Field(default="", max_length=20_000)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
        return value


class Violation(BaseModel):
    rule_id: str
    severity: Severity
    message: str
    evidence: str
    policy_version: str = "2026.1"


class AuditResult(BaseModel):
    event_id: str
    call_id: str
    agent_id: str
    passed: bool
    risk_score: int = Field(ge=0, le=100)
    violations: list[Violation]
    redacted_transcript: str
    audited_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    policy_version: str = "2026.1"


class BatchAuditRequest(BaseModel):
    events: list[CallEvent] = Field(min_length=1, max_length=1000)
