"""Chat actions. No Streamlit dependency."""
from chat import models
from config import settings


def send_message(db, sender, recipient, text):
    """Store a message. Ignore empty text."""
    text = text.strip()
    if text:
        db.send_message(sender, recipient, text)


def get_conversation(db, a, b):
    """Return the messages between a and b, oldest first."""
    return db.get_conversation(a, b)


def list_chats(db, me):
    """Return the usernames I have messages with, newest conversation first."""
    return db.list_conversations(me)


def chat_summaries(db, me):
    """Return my chats, newest first, each with its messages and last message."""
    return models.summaries(me, db.list_my_messages(me))


def search_users(db, me, query):
    """Return usernames that match the query. Empty for a short query."""
    query = query.strip()
    if len(query) < settings.SEARCH_MIN_LENGTH:
        return []
    return db.search_users(query, me)
