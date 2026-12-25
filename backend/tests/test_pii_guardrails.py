"""Unit tests for M6 PII masking, STOP opt-out, and refund/discount policy guardrails."""

from app.guardrails.opt_out import is_stop_request
from app.guardrails.pii import mask_pii, restore_pii
from app.guardrails.policy import check_assistant_policy, is_abusive_message


def test_pii_masking_and_restore():
    raw = "Hi I am Ananya Sharma, call me on 9876543210 or ananya@example.com. Deliver to Flat 4B, MG Road."
    res = mask_pii(raw, known_names=["Ananya Sharma"])

    assert "9876543210" not in res.masked_text
    assert "ananya@example.com" not in res.masked_text
    assert "Flat 4B" not in res.masked_text
    assert "Ananya Sharma" not in res.masked_text
    assert set(res.masked_categories) == {"email", "phone", "house_number", "name"}

    restored = restore_pii(res.masked_text, res.vault)
    assert restored == raw


def test_stop_keyword_detection():
    assert is_stop_request("STOP") is True
    assert is_stop_request("stop please") is True
    assert is_stop_request("unsubscribe") is True
    assert is_stop_request("Please deliver tomorrow morning") is False


def test_policy_blocks_refund_and_discount_promises():
    safe, text = check_assistant_policy("I will give you a 20% discount if you accept today.", "en")
    assert safe is False
    assert "cannot approve refunds or discounts" in text

    safe2, text2 = check_assistant_policy("We will issue a refund right away.", "en")
    assert safe2 is False

    safe3, text3 = check_assistant_policy("I can reschedule your delivery for tomorrow morning.", "en")
    assert safe3 is True
    assert text3 == "I can reschedule your delivery for tomorrow morning."


def test_abuse_detection():
    assert is_abusive_message("this is a scam company") is True
    assert is_abusive_message("please deliver tomorrow evening") is False
