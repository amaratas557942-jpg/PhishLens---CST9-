"""Storage selection, like Django DATABASES. Only this file reads st.secrets."""
import logging

import streamlit as st

from core.backends.firestore import FirestoreStore
from core.backends.local import LocalStore

log = logging.getLogger(__name__)


def choose_store(secrets):
    """Return FirestoreStore when secrets have a [firebase] table, else LocalStore."""
    try:
        service_account = secrets["firebase"]
    except Exception:
        return LocalStore()
    return FirestoreStore(service_account)


def seed_demo_accounts(db, secrets):
    """Create the accounts listed under [[demo_accounts]] in the secrets, if they do not exist yet.

    The local file backend starts empty after every restart of a hosted app, so this keeps
    the demo accounts available. Existing accounts are left unchanged. Returns the number created.
    """
    try:
        accounts = list(secrets["demo_accounts"])
    except Exception:
        return 0
    created = 0
    for account in accounts:
        try:
            if db.create_user(str(account["username"]), str(account["password"]),
                              str(account["name"]), str(account["email"])):
                created += 1
        except (KeyError, TypeError, ValueError) as error:
            # A bad entry must not stop the app; the message never includes the password.
            log.warning("Skipped a demo account (%s): %s", account.get("username", "?")
                        if hasattr(account, "get") else "?", error)
    return created


@st.cache_resource(show_spinner=False)
def get_store():
    db = choose_store(st.secrets)
    seed_demo_accounts(db, st.secrets)  # once per server process
    return db
