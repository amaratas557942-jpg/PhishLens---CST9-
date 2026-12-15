"""Safety summary: what PhishLens found in the links you received."""
import pandas as pd
import streamlit as st

from accounts import models as accounts_models
from chat import links, utils
from chat.checks import check_of
from phishing import services as phishing_services
from phishing import visuals

LEVELS = ("Low", "Medium", "High")


def received_links(me, summaries):
    """Every link someone sent me, once per message, with its check.

    Each item: url, host, sender, created_at, level, score (None if the check failed).
    """
    found = []
    for item in summaries:
        for msg in item["messages"]:
            if msg["sender"] == me:
                continue
            for url in utils.extract_urls(msg["text"]):
                check = check_of(url)
                found.append({
                    "url": url,
                    "host": links.host_of(url),
                    "sender": msg["sender"],
                    "created_at": msg.get("created_at", 0),
                    "level": check["level"] if check else "Medium",
                    "score": check["score"] if check else None,
                })
    return found


def counts_of(found):
    return {level: sum(1 for f in found if f["level"] == level) for level in LEVELS}


def split_bar(counts):
    """One bar split by level. Only counts and fixed colours go into the HTML."""
    total = sum(counts.values())
    if not total:
        return ""
    parts = "".join(
        f'<div style="width:{counts[level] / total * 100:.2f}%;background:{visuals.COLORS[level]}"></div>'
        for level in LEVELS
        if counts[level]
    )
    return (
        '<div style="display:flex;height:14px;border-radius:999px;overflow:hidden;gap:3px;'
        f'margin:0.4rem 0 1rem 0">{parts}</div>'
    )


def model_card():
    meta = phishing_services.load_metadata()
    name, exp = next((n, e) for n, e in meta["experiments"].items() if n in meta["deployed_variant"])
    test = exp["test"]
    st.markdown("#### About the model")
    st.caption(
        f"{meta['model']} · {meta['deployed_variant']} · {len(meta['selected_features'])} URL features · "
        f"trained on {meta['train_rows']:,} URLs, tested on {meta['test_rows']:,} it never saw"
    )
    false_alarms = exp.get("false_alarms")
    if false_alarms:
        # Config D: lead with what it was built to improve, next to the Lab 2 model (Config C).
        before = meta.get("comparison_same_test_set", {}).get("C: Tuned", {})
        cols = st.columns(4)
        cols[0].metric("Real websites flagged", f"{false_alarms['real HTTPS sites flagged %']:.1f}%",
                       delta=(f"{false_alarms['real HTTPS sites flagged %'] - before['real HTTPS sites flagged %']:+.1f} "
                              "pts vs Config C") if before else None, delta_color="inverse", border=True)
        cols[1].metric("Outside real sites flagged", f"{int(false_alarms['outside real sites flagged (of 116)'])} of 116",
                       delta=(f"{int(false_alarms['outside real sites flagged (of 116)'] - before['outside real sites flagged (of 116)'])} "
                              "vs Config C") if before else None, delta_color="inverse", border=True)
        cols[2].metric("Outside phishing caught", f"{int(false_alarms['outside phishing caught (of 40)'])} of 40", border=True)
        cols[3].metric("ROC-AUC", f"{test['roc_auc']:.3f}", border=True)
        st.caption(
            "Real websites flagged: share of real HTTPS websites in the test set that the model rates as phishing. "
            "Outside sites: 116 real websites and 40 phishing-style links that are in neither training dataset."
        )
        return
    cols = st.columns(4)
    for col, (label, key) in zip(cols, [("Accuracy", "accuracy"), ("F1-score", "f1"),
                                        ("ROC-AUC", "roc_auc"), ("Precision", "precision")]):
        col.metric(label, f"{test[key]:.1%}" if key == "accuracy" else f"{test[key]:.3f}", border=True)


def summary_screen(me, summaries, profiles):
    st.markdown("## :material/insights: Safety summary")
    st.caption("Every link other people sent you, checked by PhishLens.")
    found = received_links(me, summaries)
    counts = counts_of(found)
    cols = st.columns(4)
    cols[0].metric("Links received", len(found), border=True)
    cols[1].metric("Looked safe", counts["Low"], border=True)
    cols[2].metric("Suspicious", counts["Medium"], border=True)
    cols[3].metric("Likely phishing", counts["High"], border=True)
    if not found:
        st.info("No one has sent you a link yet. When they do, PhishLens checks it and it shows up here.")
    else:
        st.markdown(split_bar(counts), unsafe_allow_html=True)
        caught = counts["Medium"] + counts["High"]
        if caught:
            st.markdown(
                f"PhishLens warned you about **{caught}** of **{len(found)}** links "
                f"({caught / len(found):.0%}) before you could open them."
            )
        st.markdown("#### Riskiest links")
        tz = st.context.timezone
        rows = sorted(found, key=lambda f: -1 if f["score"] is None else f["score"], reverse=True)
        table = pd.DataFrame([
            {
                "Score": f["score"],
                "Verdict": links.BADGES[f["level"]],
                "Goes to": f["host"],
                "From": accounts_models.display_name(f["sender"], profiles.get(f["sender"])),
                "When": utils.day_label(f["created_at"], tz),
            }
            for f in rows
        ])
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d",
                                                         width="small"),
            },
        )
    st.write("")
    model_card()

