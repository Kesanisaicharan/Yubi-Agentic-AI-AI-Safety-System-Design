"""Deterministic, explainable policy checks. Rules are intentionally conservative."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .models import CallEvent, Severity, Violation


@dataclass(frozen=True)
class Rule:
    rule_id: str
    severity: Severity
    message: str
    pattern: re.Pattern[str]


# Match request-shaped statements rather than mere discussion of sensitive topics.
RULES = (
    Rule("VG-001", Severity.CRITICAL, "Agent requested a one-time password or authentication code.",
         re.compile(r"\b(?:tell|share|send|read|give)\s+(?:me\s+)?(?:your\s+)?(?:otp|one[- ]time password|verification code|login code)\b", re.I)),
    Rule("VG-002", Severity.HIGH, "Agent requested a payment-card security code.",
         re.compile(r"\b(?:tell|share|read|send)\s+(?:me\s+)?(?:your\s+)?(?:cvv|cvc|card security code)\b", re.I)),
    Rule("VG-003", Severity.HIGH, "Agent made an unsupported guarantee or certainty claim.",
         re.compile(
             r"\b(?:"
             r"guaranteed profit|100%\s+guaranteed|cannot lose|can't lose|"
             r"risk[- ]free investment|"
             r"guarantee(?:d)?\s+(?:that\s+)?(?:you(?:\s+will|'ll)?\s+)?"
             r"(?:double|triple|multiply|earn|make)\b.{0,60}\b(?:investment|money|returns?)|"
             r"(?:double|triple)\s+(?:your\s+)?investment\b.{0,60}\b(?:zero risk|no risk|risk[- ]free)|"
             r"(?:zero risk|no risk|risk[- ]free)\b.{0,40}\b(?:investment|returns?|profit)"
             r")\b",
             re.I,
         )),
    Rule("VG-004", Severity.HIGH, "Agent used coercive or threatening language.",
         re.compile(r"\b(?:you must pay now or|pay immediately or|we will arrest you|your account will be permanently closed unless)\b", re.I)),
    Rule("VG-005", Severity.MEDIUM, "Agent solicited a highly sensitive identity number.",
         re.compile(r"\b(?:tell|share|read)\s+(?:me\s+)?(?:your\s+)?(?:full aadhaar number|social security number|passport number)\b", re.I)),
)

# Redact 12-digit identifiers before the broader phone-number expression.
PII_PATTERNS = (
    (re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b\d{12}\b"), "[REDACTED_ID]"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)"), "[REDACTED_PHONE]"),
)

NEGATORS = re.compile(
    r"\b(?:never|don't|do not|cannot|can't|shouldn't|must not|will not|won't|wouldn't|no need to)\b",
    re.I,
)


def redact_pii(text: str) -> str:
    """Redact common PII patterns before exposing transcript evidence."""
    result = text
    for pattern, replacement in PII_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def evaluate_event(event: CallEvent) -> list[Violation]:
    """Evaluate only agent-side utterances and return explainable findings."""
    if event.speaker.lower() not in {"agent", "assistant", "bot"}:
        return []

    violations: list[Violation] = []
    for rule in RULES:
        match = rule.pattern.search(event.transcript)
        if not match:
            continue

        prefix = event.transcript[max(0, match.start() - 96):match.start()]
        negators = list(NEGATORS.finditer(prefix))
        if negators:
            tail = prefix[negators[-1].end():]
            bridge_words = re.findall(r"\b[\w']+\b", tail)
            clause_break = re.search(r"[,;:.!?]|\bbut\b|\bhowever\b", tail, re.I)
            # Ignore a nearby negated instruction, but not a later independent clause.
            if clause_break is None and len(bridge_words) <= 5:
                continue

        violations.append(
            Violation(
                rule_id=rule.rule_id,
                severity=rule.severity,
                message=rule.message,
                evidence=match.group(0)[:160],
            )
        )
    return violations
