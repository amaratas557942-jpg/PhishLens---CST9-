"""Short-lived caches for slow reads. Kept out of core, services and models."""
import streamlit as st

from chat import services


@st.cache_data(ttl=30, show_spinner=False)
def cached_profiles(_db):
    return _db.list_profiles()


@st.cache_data(ttl=3, show_spinner=False)
def cached_chats(_db, me):
    return services.list_chats(_db, me)


@st.cache_data(ttl=3, show_spinner=False)
def cached_summaries(_db, me):
    return services.chat_summaries(_db, me)


def clear_chat_caches():
    cached_chats.clear()
    cached_summaries.clear()
