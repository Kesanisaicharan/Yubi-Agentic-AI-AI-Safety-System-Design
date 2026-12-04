"""Audit storage backends with atomic call-id idempotency."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock
from typing import Protocol

from .models import AuditResult


class AuditStore(Protocol):
    def insert_if_absent(self, result: AuditResult) -> AuditResult: ...
    def get(self, call_id: str) -> AuditResult | None: ...
    def metrics(self) -> dict[str, int | float]: ...


class InMemoryAuditStore:
    """Bounded process-local store for tests and lightweight development."""

    def __init__(self, max_records: int = 100_000):
        if max_records < 1:
            raise ValueError("max_records must be >= 1")
        self._lock = RLock()
        self._records: dict[str, AuditResult] = {}
        self._max_records = max_records
        self._audited = 0
        self._violations = 0
        self._blocked = 0

    def insert_if_absent(self, result: AuditResult) -> AuditResult:
        with self._lock:
            existing = self._records.get(result.call_id)
            if existing is not None:
                return existing
            if len(self._records) >= self._max_records:
                del self._records[next(iter(self._records))]
            self._records[result.call_id] = result
            self._audited += 1
            self._violations += len(result.violations)
            self._blocked += int(not result.passed)
            return result

    def get(self, call_id: str) -> AuditResult | None:
        with self._lock:
            return self._records.get(call_id)

    def metrics(self) -> dict[str, int | float]:
        with self._lock:
            return _metrics(self._audited, self._violations, self._blocked, len(self._records))


class SQLiteAuditStore:
    """Durable single-node store. Use PostgreSQL for multi-replica production."""

    def __init__(self, database_path: str = "data/voiceguard.db", max_records: int = 100_000):
        if max_records < 1:
            raise ValueError("max_records must be >= 1")
        self.database_path = database_path
        self.max_records = max_records
        if database_path != ":memory:":
            Path(database_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS audit_records (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id TEXT NOT NULL UNIQUE,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS audit_counters (
                    singleton_id INTEGER PRIMARY KEY CHECK (singleton_id = 1),
                    audited INTEGER NOT NULL DEFAULT 0,
                    violations INTEGER NOT NULL DEFAULT 0,
                    blocked INTEGER NOT NULL DEFAULT 0
                )"""
            )
            connection.execute(
                "INSERT OR IGNORE INTO audit_counters(singleton_id) VALUES (1)"
            )

    def insert_if_absent(self, result: AuditResult) -> AuditResult:
        payload = result.model_dump_json()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT result_json FROM audit_records WHERE call_id = ?",
                (result.call_id,),
            ).fetchone()
            if existing is not None:
                connection.commit()
                return AuditResult.model_validate_json(existing["result_json"])

            connection.execute(
                "INSERT INTO audit_records(call_id, result_json) VALUES (?, ?)",
                (result.call_id, payload),
            )
            connection.execute(
                """UPDATE audit_counters
                   SET audited = audited + 1,
                       violations = violations + ?,
                       blocked = blocked + ?
                   WHERE singleton_id = 1""",
                (len(result.violations), int(not result.passed)),
            )
            connection.execute(
                """DELETE FROM audit_records
                   WHERE sequence NOT IN (
                       SELECT sequence FROM audit_records
                       ORDER BY sequence DESC LIMIT ?
                   )""",
                (self.max_records,),
            )
            connection.commit()
        return result

    def get(self, call_id: str) -> AuditResult | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT result_json FROM audit_records WHERE call_id = ?",
                (call_id,),
            ).fetchone()
        return AuditResult.model_validate_json(row["result_json"]) if row else None

    def metrics(self) -> dict[str, int | float]:
        with self._connect() as connection:
            counters = connection.execute(
                "SELECT audited, violations, blocked FROM audit_counters WHERE singleton_id = 1"
            ).fetchone()
            stored = connection.execute("SELECT COUNT(*) AS n FROM audit_records").fetchone()["n"]
        return _metrics(counters["audited"], counters["violations"], counters["blocked"], stored)


def _metrics(audited: int, violations: int, blocked: int, stored: int) -> dict[str, int | float]:
    return {
        "audited_events": audited,
        "violations": violations,
        "blocked_events": blocked,
        "violation_rate": round(blocked / audited, 4) if audited else 0.0,
        "stored_records": stored,
    }
