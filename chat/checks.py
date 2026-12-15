"""Cached link checks shared by the chat, the send warning and the safety summary."""
import streamlit as st

from chat import utils
from phishing import services as phishing_services


@st.cache_data(show_spinner=False)
def cached_check(url):
    result = phishing_services.analyze_url(url, explain=False)  # the cards need no factor bars
    return {"level": result["level"], "score": result["score"]}


def check_of(url):
    try:
        return cached_check(url)
    except Exception:
        return None  # a failed score counts as suspicious, and is not cached


def risky_links(text):
    """Return the links in text that are not Low, each as {url, level, score}.

    A link whose check failed counts as Medium with no score, the same as in the chat.
    """
    risky = []
    for url in utils.extract_urls(text):
        check = check_of(url)
        level = check["level"] if check else "Medium"
        if level != "Low":
            risky.append({"url": url, "level": level, "score": check["score"] if check else None})
    return risky
