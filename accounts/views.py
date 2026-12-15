"""Login and signup screen."""
import streamlit as st

from accounts import services
from chat import utils
from chat.cache import cached_profiles
from config import settings
from phishing import services as phishing_services
from phishing.views import result_panel

LOGIN_CSS = """
<style>
.stApp {
    background-image:
        radial-gradient(900px 520px at 8% -8%, rgba(34, 211, 238, 0.20), transparent 60%),
        radial-gradient(800px 520px at 100% 0%, rgba(37, 99, 235, 0.20), transparent 60%),
        radial-gradient(700px 500px at 50% 110%, rgba(8, 145, 178, 0.14), transparent 60%);
    background-attachment: fixed;
}
.st-key-auth-card, .st-key-try-card {
    padding: 1.75rem 1.75rem 1.25rem 1.75rem; border-radius: 1.2rem;
    border: 1px solid rgba(128, 128, 128, 0.28); background: rgba(128, 128, 128, 0.07);
    backdrop-filter: blur(10px); box-shadow: 0 18px 50px rgba(2, 8, 23, 0.25);
}
.st-key-auth-card img { filter: drop-shadow(0 0 16px rgba(34, 211, 238, 0.65)); }
.st-key-auth-card h1 {
    background: linear-gradient(90deg, #22D3EE, #3B82F6); -webkit-background-clip: text; background-clip: text;
    color: transparent; padding-bottom: 0.1rem;
}
.st-key-try-examples button { min-height: 2rem; padding: 0.15rem 0.7rem; border-radius: 999px; }
.st-key-try-examples button p { font-size: 0.8rem; }
.pill-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0.2rem 0 0.6rem 0; }
.pill { font-size: 0.78rem; padding: 0.2rem 0.65rem; border-radius: 999px; border: 1px solid rgba(128,128,128,0.3);
        background: rgba(128,128,128,0.08); }
</style>
"""

# Links people can try on the login page with one click: two safe, three phishing-like.
TRY_EXAMPLES = (
    "www.google.com",
    "https://www.messenger.com",
    "gcash-promo.top/claim?id=5",
    "login.paypal.com.account-check.example",
    "192.168.1.1/login.php",
)
TRY_MAX_LENGTH = 2000


@st.cache_data(show_spinner=False, max_entries=500)
def cached_analysis(url):
    return phishing_services.analyze_url(url)


def try_target(text):
    """Return the link to check from the typed text, or None if it does not look like a link."""
    text = (text or "").strip()[:TRY_MAX_LENGTH]
    found = utils.extract_urls(text)
    if found:
        return found[0]
    if text and " " not in text and "." in text:
        return text
    return None


def use_example(url):
    st.session_state.try_url = url
    st.session_state.try_checked = url


def run_try():
    st.session_state.try_checked = st.session_state.get("try_url", "")


def try_a_link():
    """Check any link without an account. Only the link text is scored; the page is never opened."""
    with st.container(key="try-card"):
        st.markdown("### :material/travel_explore: Try a link")
        st.caption("No account needed. Paste any link, or tap an example. PhishLens never opens the page.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            st.text_input("Link to check", key="try_url", placeholder="e.g. gcash-promo.top/claim",
                          label_visibility="collapsed", on_change=run_try)
            st.button("Check", key="try_btn", type="primary", icon=":material/shield:", on_click=run_try)
        with st.container(key="try-examples", horizontal=True, gap="xsmall"):
            for i, example in enumerate(TRY_EXAMPLES):
                st.button(example, key=f"try_ex_{i}", type="secondary", on_click=use_example, args=(example,))
        typed = st.session_state.get("try_checked")
        if typed is None:
            return
        target = try_target(typed)
        if target is None:
            st.warning("That doesn't look like a link. Try something like example.com/login.", icon=":material/link_off:")
            return
        try:
            result = cached_analysis(target)
        except Exception:
            st.error("The model could not check this link right now. Please try again.", icon=":material/error:")
            return
        result_panel(result, target)


def submit(db, request):
    """Run the log in or sign up call. Return (tab, message) on failure, else None."""
    kind, *args = request
    if kind == "login":
        user = services.login(db, *args)
        message = "Wrong username or password."
    else:
        try:
            user = services.signup(db, *args)
        except ValueError as err:
            return kind, str(err)
        message = "That username is taken."
        if user:
            cached_profiles.clear()
    if not user:
        return kind, message
    st.session_state.user = user
    st.session_state.pop("auth_tab", None)
    return None


def login_screen(db, slot):
    # A click only stores the request. The next run leaves the slot empty, then does the slow call.
    request = st.session_state.pop("auth_request", None)
    error = None
    if request:
        st.session_state.auth_tab = "Log in" if request[0] == "login" else "Sign up"  # the empty slot resets the tabs
        slot.empty()
        error = submit(db, request)
        if error is None:
            st.rerun()
    with slot.container():
        st.markdown(LOGIN_CSS, unsafe_allow_html=True)
        _, middle, _ = st.columns([1, 6, 1])
        with middle, st.container(key="auth-card"):
            st.image(str(settings.LOGO_PATH), width=56)
            st.title("PhishLens Chat")
            st.caption(
                "Chat with friends while a machine learning model checks every link in your messages "
                "for phishing, before you open it."
            )
            tab_login, tab_signup = st.tabs(["Log in", "Sign up"], default=st.session_state.get("auth_tab"))
            with tab_login:
                username = st.text_input("Username", key="login_user")
                password = st.text_input("Password", type="password", key="login_pass")
                if st.button("Log in", key="login_btn", type="primary", width="stretch"):
                    st.session_state.auth_request = ("login", username, password)
                    st.rerun()
                if error and error[0] == "login":
                    st.error(error[1])
            with tab_signup:
                name = st.text_input("Name", key="signup_name", help="Shown to other users, 1-50 characters")
                email = st.text_input("Email", key="signup_email", help="Stored as a contact field. Not verified.")
                username = st.text_input("Username", key="signup_user", help="3-20 letters or digits")
                password = st.text_input("Password", type="password", key="signup_pass", help="At least 4 characters")
                if st.button("Sign up", key="signup_btn", type="primary", width="stretch"):
                    st.session_state.auth_request = ("signup", username, password, name, email)
                    st.rerun()
                if error and error[0] == "signup":
                    st.error(error[1])
        with middle:
            try_a_link()
