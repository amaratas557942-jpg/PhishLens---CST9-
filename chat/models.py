"""Message document builder. No Streamlit dependency."""
import time
import uuid

from config import settings


def conversation_id(a, b):
    return "__".join(sorted([a, b]))


def chat_uuid(a, b):
    """Return the URL id of the chat between a and b. Same value in both directions."""
    return str(uuid.uuid5(settings.CHAT_URL_NAMESPACE, conversation_id(a, b)))


def partner_for_uuid(value, me, usernames):
    """Return the user whose chat with me has this URL id, else None."""
    return next((u for u in usernames if u != me and chat_uuid(me, u) == value), None)


def new_message(sender, recipient, text):
    """Return the message document stored under messages/{auto-id}."""
    return {
        "conversation_id": conversation_id(sender, recipient),
        "sender": sender,
        "recipient": recipient,
        "text": text,
        "created_at": time.time(),
    }


def partners(me, messages):
    """Return who me has messages with, newest conversation first."""
    latest = {}
    for m in messages:
        if me in (m["sender"], m["recipient"]):
            other = m["recipient"] if m["sender"] == me else m["sender"]
            latest[other] = max(latest.get(other, 0), m["created_at"])
    return sorted(latest, key=latest.get, reverse=True)


def summaries(me, messages):
    """Group my messages by chat partner, newest conversation first.

    Each item: {"partner": username, "messages": [oldest ... newest], "last": newest message}.
    """
    by_partner = {}
    for m in messages:
        if me in (m["sender"], m["recipient"]):
            other = m["recipient"] if m["sender"] == me else m["sender"]
            by_partner.setdefault(other, []).append(m)
    items = []
    for other, found in by_partner.items():
        found.sort(key=lambda m: m["created_at"])
        items.append({"partner": other, "messages": found, "last": found[-1]})
    items.sort(key=lambda item: item["last"]["created_at"], reverse=True)
    return items
