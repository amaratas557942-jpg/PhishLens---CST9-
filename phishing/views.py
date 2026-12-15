"""Link check result: the warning pop-up and the panel shared with the login page."""
import html

import streamlit as st

from chat import links
from phishing import services, visuals

LEVEL_COLOR = {"Low": "green", "Medium": "orange", "High": "red"}
LEVEL_ICON = {"Low": ":material/verified_user:", "Medium": ":material/warning:", "High": ":material/gpp_bad:"}


def result_panel(result, url):
    """Draw the verdict, gauge, destination, warning signs and factor bars for one result."""
    level = result["level"]
    st.markdown(visuals.CSS, unsafe_allow_html=True)
    st.markdown(visuals.banner_html(level), unsafe_allow_html=True)
    gauge_col, info_col = st.columns([2, 3], vertical_alignment="center")
    gauge_col.markdown(visuals.gauge_svg(result["score"], level), unsafe_allow_html=True)
    with info_col:
        st.badge(f"{level} risk", icon=LEVEL_ICON[level], color=LEVEL_COLOR[level])
        st.caption("Really goes to")
        st.markdown(f'<div class="pl-host">{html.escape(links.host_of(url))}</div>', unsafe_allow_html=True)
        st.code(url, language=None, wrap_lines=True)

    if result["reasons"]:
        # The reasons are fixed sentences from phishing/reasons.py, never user text.
        st.markdown("**Warning signs**\n" + "".join(f"\n- {reason}" for reason in result["reasons"]))
    if result.get("factors"):
        st.markdown("**What moved the score**")
        st.markdown(visuals.factors_html(result["factors"]), unsafe_allow_html=True)
        st.caption(
            "Each bar is how many points one feature of the link added to or took away from the "
            "Random Forest's score, averaged over its trees."
        )
    st.caption("PhishLens reads only the link text and never opens the page. The score is a guide, not a guarantee.")


@st.dialog("Link check", icon=":material/shield:", width="medium")
def show_warning(url):
    result = services.analyze_url(url)  # waits for the background model load if it is still running
    result_panel(result, url)
    col1, col2 = st.columns(2)
    if col1.button("Go back", type="primary", icon=":material/arrow_back:", width="stretch"):
        st.rerun()
    col2.link_button("Open anyway", services.normalize_url(url), icon=":material/open_in_new:", width="stretch")
