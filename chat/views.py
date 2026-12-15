"""Conversation view and chat screen."""
import html

import streamlit as st

from accounts import models as accounts_models
from chat import links, models, services, utils
from chat.cache import cached_profiles, cached_summaries, clear_chat_caches
from chat.checks import check_of, risky_links
from chat.message_ui import message_body
from chat.summary import summary_screen
from config import settings
from phishing import services as phishing_services
from phishing import visuals
from phishing.views import show_warning

# Consecutive messages from one person within this many seconds share one avatar and time.
GROUP_SECONDS = 5 * 60
# A transparent avatar keeps grouped bubbles lined up under the shown avatar.
BLANK_AVATAR = (
    "data:image/svg+xml;base64,"
    "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI2NCIgaGVpZ2h0PSI2NCIvPg=="
)

LIST_CSS = """
<style>
.st-key-chat-list button, .st-key-found-list button {
    justify-content: flex-start;
    text-align: left;
    border: none;
    padding-top: 0.45rem;
    padding-bottom: 0.45rem;
}
.st-key-chat-list button div, .st-key-found-list button div {
    justify-content: flex-start;
}
.st-key-chat-list button p, .st-key-found-list button p {
    text-align: left;
    line-height: 1.35;
}
.st-key-chat-list button[data-testid="stBaseButton-primary"],
.st-key-found-list button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, rgba(8, 145, 178, 0.28), rgba(37, 99, 235, 0.14));
    color: inherit;
    box-shadow: inset 3px 0 0 #22D3EE;
}
[class*="st-key-msg_"][class*="_mine"] {
    background: linear-gradient(135deg, #0891B2, #2563EB);
    box-shadow: 0 4px 14px rgba(8, 145, 178, 0.25);
    border-radius: 1.1rem 1.1rem 0.3rem 1.1rem;
    width: fit-content;
    max-width: 75%;
    padding: 0.65rem 1rem;
    margin-left: auto;
    text-align: left;
    color: #ffffff;
}
[class*="st-key-msg_"][class*="_theirs"] [data-testid="stChatMessage"] {
    background: transparent;
    padding: 0;
    margin-right: auto;
    align-items: flex-end;
}
[class*="st-key-msg_"][class*="_theirs"] [data-testid="stChatMessageContent"] {
    background: rgba(128, 128, 128, 0.15);
    border-radius: 1.1rem 1.1rem 1.1rem 0.3rem;
    flex: 0 1 auto;
    margin: 0;
    width: fit-content;
    max-width: 75%;
    padding: 0.65rem 1rem;
    color: inherit;
}
[data-testid="stMainBlockContainer"] { max-width: 58rem; }
.day-divider { display: flex; align-items: center; gap: 0.75rem; margin: 0.9rem 0 0.9rem 0;
               font-size: 0.75rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; opacity: 0.6; }
.day-divider::before, .day-divider::after { content: ""; flex: 1; height: 1px; background: rgba(128, 128, 128, 0.35); }
.group-gap { height: 0.45rem; }
.me-card { display: flex; align-items: center; gap: 0.75rem; padding: 0.65rem 0.8rem; margin-bottom: 0.25rem;
           border-radius: 0.9rem; border: 1px solid rgba(128, 128, 128, 0.22);
           background: linear-gradient(135deg, rgba(8, 145, 178, 0.18), rgba(37, 99, 235, 0.08)); }
.me-card img { width: 40px; height: 40px; border-radius: 50%; flex: none; }
.me-card .who { line-height: 1.25; overflow-wrap: anywhere; }
.me-card .who small { opacity: 0.65; }
.chat-head { display: flex; align-items: center; gap: 0.85rem; padding: 0.2rem 0 0.4rem 0; }
.chat-head img { width: 48px; height: 48px; border-radius: 50%; flex: none;
                 box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.35); }
.chat-head .name { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 800; font-size: 1.35rem;
                   line-height: 1.2; overflow-wrap: anywhere; }
.chat-head .sub { font-size: 0.85rem; opacity: 0.65; }
.shield-pill { margin-left: auto; flex: none; font-size: 0.78rem; font-weight: 600; color: #22D3EE;
               padding: 0.3rem 0.7rem; border-radius: 999px; border: 1px solid rgba(34, 211, 238, 0.45);
               background: rgba(34, 211, 238, 0.08); white-space: nowrap; }
.hero { padding: 1.6rem 1.6rem 1.3rem 1.6rem; border-radius: 1.1rem; margin-bottom: 1rem;
        border: 1px solid rgba(128, 128, 128, 0.22);
        background: radial-gradient(600px 220px at 0% 0%, rgba(34, 211, 238, 0.22), transparent 70%),
                    radial-gradient(500px 220px at 100% 100%, rgba(37, 99, 235, 0.22), transparent 70%); }
.hero img { width: 54px; height: 54px; filter: drop-shadow(0 0 14px rgba(34, 211, 238, 0.55)); }
.hero h2 { margin: 0.5rem 0 0.2rem 0; padding: 0; }
.hero p { margin: 0; opacity: 0.8; }
.tile { height: 100%; padding: 1rem; border-radius: 0.9rem; border: 1px solid rgba(128, 128, 128, 0.22);
        background: rgba(128, 128, 128, 0.06); }
.tile .ic { font-size: 1.4rem; }
.tile b { display: block; margin: 0.3rem 0 0.2rem 0; font-family: 'Plus Jakarta Sans', Inter, sans-serif; }
.tile span { font-size: 0.88rem; opacity: 0.75; }
@media (max-width: 640px) {
    .shield-pill { display: none; }
    [class*="st-key-msg_"][class*="_mine"],
    [class*="st-key-msg_"][class*="_theirs"] [data-testid="stChatMessageContent"] { max-width: 88%; }
}
</style>
"""


def show_message(msg, i, mine, show_time):
    text = msg["text"]
    checks = {url: check_of(url) for url in utils.extract_urls(text)}
    levels = {url: (check or {}).get("level") for url, check in checks.items()}
    scores = {url: check["score"] for url, check in checks.items() if check}
    has_time = show_time and "created_at" in msg
    result = message_body(
        key=f"body_{i}",
        data={
            "segments": links.build_segments(text, levels),
            "cards": links.build_cards(text, levels, scores),
            "align": "right" if mine else "left",
            "time": utils.clock_time(msg["created_at"], st.context.timezone) if has_time else "",
        },
        width="content",
        on_open_change=lambda: None,
    )
    if result.open:
        links.open_checked(text, result.open, show_warning)


def layout(messages, tz_name):
    """For each message: (new day label or None, starts a group, ends a group)."""
    marks = []
    for i, msg in enumerate(messages):
        prev = messages[i - 1] if i else None
        nxt = messages[i + 1] if i + 1 < len(messages) else None
        when = msg.get("created_at", 0)
        new_day = prev is None or utils.day_of(prev.get("created_at", 0), tz_name) != utils.day_of(when, tz_name)

        def same_group(a, b):
            return (
                a["sender"] == b["sender"]
                and abs(b.get("created_at", 0) - a.get("created_at", 0)) <= GROUP_SECONDS
                and utils.day_of(a.get("created_at", 0), tz_name) == utils.day_of(b.get("created_at", 0), tz_name)
            )

        starts = prev is None or new_day or not same_group(prev, msg)
        ends = nxt is None or not same_group(msg, nxt)
        marks.append((utils.day_label(when, tz_name) if new_day else None, starts, ends))
    return marks


@st.fragment(run_every=settings.POLL_SECONDS)
def conversation_view(db, me, other, profiles):
    messages = services.get_conversation(db, me, other)
    tz_name = st.context.timezone
    with st.container(gap="xxsmall"):
        for i, (msg, (day, starts, ends)) in enumerate(zip(messages, layout(messages, tz_name))):
            if day:
                st.markdown(f'<div class="day-divider">{html.escape(day)}</div>', unsafe_allow_html=True)
            elif starts and i:
                st.markdown('<div class="group-gap"></div>', unsafe_allow_html=True)
            sender = msg["sender"]
            with st.container(key=f"msg_{i}_{utils.side_for(sender, me)}"):
                if sender == me:
                    show_message(msg, i, mine=True, show_time=ends)
                else:
                    avatar = utils.avatar_for(sender, profiles.get(sender)) if ends else BLANK_AVATAR
                    with st.chat_message(sender, avatar=avatar):
                        show_message(msg, i, mine=False, show_time=ends)


def open_chat(me, username):
    st.session_state.active_chat = username
    st.session_state.view = "chat"
    st.query_params["chat"] = models.chat_uuid(me, username)


def open_summary():
    st.session_state.view = "summary"
    st.session_state.pop("active_chat", None)
    st.query_params.pop("chat", None)


def log_out():
    del st.session_state["user"]
    st.session_state.pop("active_chat", None)
    st.session_state.pop("view", None)
    st.session_state.pop("pending_send", None)
    st.query_params.clear()


def row_label(me, username, profiles, summary=None, risky=0):
    """Button label: the name, then a one-line preview and a risky-link count.

    The name and preview are user text, so every markdown symbol in them is escaped.
    """
    name = utils.plain_text(accounts_models.display_name(username, profiles.get(username)))
    if summary is None:
        return f"**{name}**  \n:gray[@{utils.plain_text(username)}]"
    last = summary["last"]
    preview = utils.plain_text(utils.preview_text(last["text"]))
    who = "You: " if last["sender"] == me else ""
    when = utils.day_label(last["created_at"], st.context.timezone)
    when = utils.clock_time(last["created_at"], st.context.timezone) if when == "Today" else when
    label = f"**{name}** :gray[· {when}]  \n:gray[{who}{preview}]"
    if risky:
        label += f"  \n:red[:material/gpp_maybe: {risky} risky link{'s' if risky != 1 else ''}]"
    return label


def person_row(me, username, profiles, active, prefix, summary=None, risky=0):
    st.button(
        row_label(me, username, profiles, summary, risky),
        key=f"{prefix}_{username}",
        icon=":material/person_search:" if summary is None else None,
        type="primary" if username == active else "tertiary",
        width="stretch",
        on_click=open_chat,
        args=(me, username),
    )


def me_card(me, profiles):
    """HTML for the signed-in user. The name is escaped, the avatar is our own SVG."""
    name = html.escape(accounts_models.display_name(me, profiles.get(me)))
    return (
        f'<div class="me-card"><img src="{utils.avatar_for(me, profiles.get(me))}" alt="">'
        f'<div class="who"><b>{name}</b><br><small>@{html.escape(me)}</small></div></div>'
    )


def chat_head(username, profiles):
    """HTML for the top of a chat. The name is escaped, the avatar is our own SVG."""
    name = html.escape(accounts_models.display_name(username, profiles.get(username)))
    return (
        f'<div class="chat-head"><img src="{utils.avatar_for(username, profiles.get(username))}" alt="">'
        f'<div><div class="name">{name}</div><div class="sub">@{html.escape(username)}</div></div>'
        '<span class="shield-pill">\U0001F6E1 Links checked by PhishLens</span></div>'
    )


def badge_guide():
    """Explain the three link badges. Used in the sidebar and on the empty chat screen."""
    st.markdown(":green-badge[Looks safe] Score below 30. The link opens directly.")
    st.markdown(":orange-badge[Suspicious] Score 30 to 69. You see a warning first.")
    st.markdown(":red-badge[Likely phishing] Score 70 or more. You see a warning first.")


def model_facts():
    meta = phishing_services.load_metadata()
    exp = next(e for name, e in meta["experiments"].items() if name in meta["deployed_variant"])
    test = exp["test"]
    text = (f"PhishLens is a Random Forest trained on {meta['train_rows']:,} URLs. On {meta['test_rows']:,} "
            f"unseen URLs it scored an F1-score of {test['f1']:.3f} and a ROC-AUC of {test['roc_auc']:.3f}. ")
    false_alarms = exp.get("false_alarms")
    if false_alarms:
        text += (f"It wrongly flags {false_alarms['real HTTPS sites flagged %']:.1f}% of real HTTPS websites. ")
    st.caption(text + "It reads only the link text and never opens the page, so treat the score as a guide.")


def welcome(me, profiles):
    first = accounts_models.display_name(me, profiles.get(me)).split()[0]
    logo = utils.svg_data_uri(settings.LOGO_PATH.read_text(encoding="utf-8"))
    st.markdown(
        f'<div class="hero"><img src="{logo}" alt="">'
        f"<h2>Welcome back, {html.escape(first)}</h2>"
        "<p>Pick a chat on the left, or search for someone to start one. "
        "Every link anyone sends you is checked before you open it.</p></div>",
        unsafe_allow_html=True,
    )
    tiles = [
        ("\U0001F50E", "Every link is scored", "A Random Forest reads each link and gives it a 0-100 risk score."),
        ("\U0001F6A7", "Warned before you click", "Suspicious links open a warning instead of the page."),
        ("\U0001F4CA", "See why", "Bars show which parts of the link pushed the score up or down."),
    ]
    for col, (icon, title, text) in zip(st.columns(3), tiles):
        col.markdown(
            f'<div class="tile"><div class="ic">{icon}</div><b>{title}</b><span>{text}</span></div>',
            unsafe_allow_html=True,
        )
    st.write("")
    st.button("Open your safety summary", icon=":material/insights:", type="primary", on_click=open_summary)
    st.markdown("**What the badges mean**")
    badge_guide()


def clear_pending():
    st.session_state.pop("pending_send", None)


@st.dialog("Send this link?", icon=":material/gpp_maybe:", width="medium", on_dismiss=clear_pending)
def confirm_send(db, me):
    pending = st.session_state.get("pending_send")
    if not pending:
        st.rerun()
    st.markdown(visuals.CSS, unsafe_allow_html=True)
    worst = "High" if any(r["level"] == "High" for r in pending["risky"]) else "Medium"
    st.markdown(visuals.banner_html(worst), unsafe_allow_html=True)
    st.markdown("Your message has a link that PhishLens rates as risky. Sending it could put your friend at risk.")
    for item in pending["risky"]:
        score = f" · {item['score']}" if item.get("score") is not None else ""
        color = "red" if item["level"] == "High" else "orange"
        st.markdown(f":{color}-badge[{links.BADGES[item['level']]}{score}] {utils.code_span(links.host_of(item['url']))}")
    st.caption("Your message")
    st.code(pending["text"], language=None, wrap_lines=True)
    col1, col2 = st.columns(2)
    if col1.button("Don't send", type="primary", icon=":material/block:", width="stretch"):
        clear_pending()
        st.rerun()
    if col2.button("Send anyway", icon=":material/send:", width="stretch"):
        services.send_message(db, me, pending["to"], pending["text"])
        clear_pending()
        clear_chat_caches()
        st.rerun()


def handle_send(db, me, active, text):
    """Send the text, or hold it for a confirmation when it has a risky link."""
    risky = risky_links(text)
    if risky:
        st.session_state.pending_send = {"to": active, "text": text, "risky": risky}
        return
    services.send_message(db, me, active, text)
    clear_chat_caches()


def resolve_active(me, profiles, db):
    """Work out the open chat from the URL and session. Return (active, profiles)."""
    wanted = st.query_params.get("chat")
    if wanted is not None:
        # Clicks set the URL and active_chat together, so the URL is never stale here.
        partner = models.partner_for_uuid(wanted, me, profiles)
        if partner is None:
            # The cache can be older than a new account, so read again before rejecting the link.
            cached_profiles.clear()
            profiles = cached_profiles(db)
            partner = models.partner_for_uuid(wanted, me, profiles)
        if partner is None:
            del st.query_params["chat"]
            st.session_state.pop("active_chat", None)
        else:
            st.session_state.active_chat = partner
            st.session_state.view = "chat"
    active = st.session_state.get("active_chat")
    if active is not None and active not in profiles:
        # The cache can be older than a new account, so read again before dropping the chat.
        cached_profiles.clear()
        profiles = cached_profiles(db)
    if active is not None and active not in profiles:
        del st.session_state["active_chat"]
        st.query_params.pop("chat", None)
        active = None
    return active, profiles


def chat_screen(db):
    me = st.session_state.user
    # Draw the fixed parts first, so they show before the slower reads below.
    st.markdown(LIST_CSS, unsafe_allow_html=True)
    st.logo(str(settings.LOGO_PATH), size="large")
    with st.sidebar:
        who = st.empty()
        who.markdown(me_card(me, {}), unsafe_allow_html=True)
        st.button(
            "Safety summary",
            icon=":material/insights:",
            type="primary" if st.session_state.get("view") == "summary" else "secondary",
            width="stretch",
            on_click=open_summary,
            key="summary_btn",
        )
        query = st.text_input("Find someone", placeholder="Username, name or exact email", key="search_query")
    profiles = cached_profiles(db)
    who.markdown(me_card(me, profiles), unsafe_allow_html=True)
    active, profiles = resolve_active(me, profiles, db)
    # Read the message box first, so the sidebar list below already sees a new chat.
    text = st.chat_input("Type a message") if active is not None else None
    if text and text.strip():
        handle_send(db, me, active, text)
    pending = st.session_state.get("pending_send")
    if pending and pending["to"] == active:
        confirm_send(db, me)
    summaries = cached_summaries(db, me)
    with st.sidebar:
        if len(query.strip()) >= settings.SEARCH_MIN_LENGTH:
            results = services.search_users(db, me, query)
            with st.container(key="found-list"):
                if not results:
                    st.caption("No users found.")
                for username in results:
                    person_row(me, username, profiles, active, "found")
        st.subheader("Your chats")
        if not summaries:
            st.info("No chats yet. Search for someone above to start one.")
        # Risky-link counts use the model only once it is loaded, so the list never waits for it.
        count_risky = phishing_services.model_ready()
        with st.container(key="chat-list", gap="xxsmall"):
            for item in summaries:
                username = item["partner"]
                risky = sum(len(risky_links(m["text"])) for m in item["messages"]) if count_risky else 0
                person_row(me, username, profiles, active, "chat", item, risky)
        with st.expander("How link checks work", icon=":material/shield:"):
            badge_guide()
            model_facts()
        st.button("Log out", icon=":material/logout:", on_click=log_out)
    if active is None:
        if st.session_state.get("view") == "summary":
            summary_screen(me, summaries, profiles)
        else:
            welcome(me, profiles)
        return
    st.markdown(chat_head(active, profiles), unsafe_allow_html=True)
    conversation_view(db, me, active, profiles)
