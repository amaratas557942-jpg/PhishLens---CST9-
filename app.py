"""PhishLens Chat: a small messaging demo that warns about phishing links."""
import streamlit as st

from accounts.views import login_screen
from chat.views import chat_screen
from core.db import get_store
from phishing.services import start_background_load

st.set_page_config(page_title="PhishLens Chat", page_icon="\U0001F6E1")
start_background_load()  # once per process; sign in never waits for the model

# The slot is empty when logged in, so Streamlit drops the old login elements at the start of the run.
slot = st.empty()
db = get_store()
if "user" in st.session_state:
    chat_screen(db)
else:
    login_screen(db, slot)
