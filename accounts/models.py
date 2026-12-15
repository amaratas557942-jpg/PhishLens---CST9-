"""User document builder. No Streamlit dependency."""
import time

from config import settings


def normalize_username(username):
    return username.strip().lower()


def normalize_email(email):
    return email.strip().lower()


def new_user(name, email, salt, pw_hash):
    """Return the user document stored under users/{username}."""
    return {"name": name, "email": email, "salt": salt, "pw_hash": pw_hash, "created_at": time.time()}


def display_name(username, profile=None):
    """Return the name to show. Old users have no name, so fall back to the username."""
    return (profile or {}).get("name") or username


def label(username, profile=None):
    """Return 'Alice (@alice)'. Return '@alice' when there is no name."""
    name = (profile or {}).get("name")
    return f"{name} (@{username})" if name else f"@{username}"


def search(query, me, users):
    """Return usernames from (username, user doc) pairs that match. Email must match exactly."""
    query = query.strip().lower()
    if len(query) < settings.SEARCH_MIN_LENGTH:
        return []
    return sorted(
        username
        for username, user in users
        if username != me
        and (
            query in username
            or query in (user.get("name") or "").lower()
            or query == (user.get("email") or "").lower()
        )
    )
