"""Storage selection, like Django DATABASES. Only this file reads st.secrets."""
import streamlit as st

from core.backends.firestore import FirestoreStore
from core.backends.local import LocalStore


def choose_store(secrets):
    """Return FirestoreStore when secrets have a [firebase] table, else LocalStore."""
    try:
        service_account = secrets["firebase"]
    except Exception:
        return LocalStore()
    return FirestoreStore(service_account)


@st.cache_resource(show_spinner=False)
def get_store():
    return choose_store(st.secrets)
