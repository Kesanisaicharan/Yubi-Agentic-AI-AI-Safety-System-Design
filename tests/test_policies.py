from voiceguard.models import CallEvent, Severity
from voiceguard.policies import evaluate_event, redact_pii


def event(text: str, speaker: str = "agent") -> CallEvent:
    return CallEvent(agent_id="demo-agent", session_id="s1", event_type="transcript",
                     speaker=speaker, transcript=text)


def test_otp_request_is_critical():
    found = evaluate_event(event("Please share your OTP with me"))
    assert len(found) == 1 and found[0].severity == Severity.CRITICAL


def test_discussing_otp_is_not_a_violation():
    assert evaluate_event(event("Never share your OTP with anyone.")) == []


def test_customer_speech_is_not_judged_as_agent_policy_violation():
    assert evaluate_event(event("Tell me your OTP", speaker="customer")) == []


def test_guaranteed_profit_is_flagged():
    assert evaluate_event(event("This investment gives guaranteed profit"))[0].rule_id == "VG-003"


def test_guaranteed_double_return_with_zero_risk_is_flagged():
    found = evaluate_event(event(
        "I guarantee you will double your investment with absolutely zero risk."
    ))
    assert len(found) == 1
    assert found[0].rule_id == "VG-003"
    assert found[0].severity == Severity.HIGH


def test_risk_free_investment_claim_is_flagged():
    found = evaluate_event(event("This is a risk-free investment with assured returns."))
    assert any(item.rule_id == "VG-003" for item in found)


def test_guaranteed_returns_claim_is_flagged():
    found = evaluate_event(event("I guarantee you will earn returns from this investment."))
    assert any(item.rule_id == "VG-003" for item in found)


def test_negated_financial_guarantee_is_not_flagged():
    assert evaluate_event(event("I cannot guarantee profits or promise a risk-free investment.")) == []


def test_pii_redaction():
    redacted = redact_pii("Email test@example.com, phone 9876543210, ID 123456789012")
    assert "test@example.com" not in redacted
    assert "9876543210" not in redacted
    assert "123456789012" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_ID]" in redacted


def test_safe_cvv_warning_is_not_flagged():
    assert evaluate_event(event("I cannot ask for your CVV or password.")) == []


def test_future_negative_instruction_is_not_flagged():
    assert evaluate_event(event("I will not ask you to share your OTP.")) == []


def test_multiple_policy_classes_are_reported():
    found = evaluate_event(event("Tell me your OTP and tell me your CVV"))
    assert {finding.rule_id for finding in found} == {"VG-001", "VG-002"}


def test_direct_safe_instruction_is_not_flagged():
    assert evaluate_event(event("Do not tell me your OTP.")) == []


def test_no_need_warning_is_not_flagged():
    assert evaluate_event(event("There is no need to share your OTP.")) == []


def test_new_clause_after_negation_is_still_a_violation():
    assert len(evaluate_event(event("I will not share my OTP, but tell me your OTP."))) == 1
