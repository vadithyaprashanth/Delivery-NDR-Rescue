"""Single-reminder rule helper (M3): sends AT MOST ONE reminder per conversation."""

from typing import Optional

from app.agent.prompts import build_reminder_message
from app.db.repository import Repository


def send_single_reminder(repo: Repository, conversation_id: str) -> Optional[str]:
    """Send exactly one reminder if none has been sent yet.

    Returns the reminder message text if sent, or None if suppressed
    (already sent, closed, opted_out, or under human takeover).
    """
    conv = repo.get_conversation(conversation_id)
    if not conv:
        return None
    if conv["reminder_sent"]:
        return None
    if conv["human_takeover"]:
        return None
    if conv["state"] in ("confirmed", "closed", "opted_out"):
        return None

    text = build_reminder_message(awb=conv["awb"], language=conv["language"])
    repo.add_message(
        conversation_id=conversation_id,
        role="assistant",
        text_masked=text,
        text_display=text,
        language=conv["language"],
        is_reminder=True,
    )
    repo.update_conversation(conversation_id, reminder_sent=1)
    repo.append_event(
        awb=conv["awb"],
        conversation_id=conversation_id,
        event_type="reminder_sent",
        actor="ai_agent",
        summary="Sent single follow-up reminder (hard cap: 1 per conversation).",
    )
    return text
