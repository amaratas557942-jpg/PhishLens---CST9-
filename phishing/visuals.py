"""HTML for the risk gauge, the factor bars and the level banner. No Streamlit dependency.

Only numbers, fixed colours and fixed labels go into this HTML. Every string is still
passed through html.escape, so a future label can never inject markup.
"""
import html

COLORS = {"Low": "#22C55E", "Medium": "#F59E0B", "High": "#EF4444"}
RAISE_COLOR = "#EF4444"
LOWER_COLOR = "#22C55E"
TITLES = {"Low": "Looks safe", "Medium": "Suspicious link", "High": "Likely phishing"}
BANNER_TEXT = {
    "Low": "PhishLens found no strong phishing signs in this link.",
    "Medium": "Some parts of this link look like phishing. Check the address before you open it.",
    "High": "Do not log in, pay, or enter OTPs or card details on this page.",
}
BANNER_ICON = {"Low": "✔", "Medium": "⚠", "High": "⛔"}


def _score(score):
    return max(0, min(100, int(score)))


def gauge_svg(score, level, size=132):
    """A ring gauge that fills to the score, coloured by level."""
    score = _score(score)
    color = COLORS.get(level, COLORS["Medium"])
    radius = 42
    circumference = 2 * 3.14159265 * radius
    filled = circumference * score / 100
    return (
        f'<svg class="pl-gauge" width="{int(size)}" height="{int(size)}" viewBox="0 0 100 100" role="img" '
        f'aria-label="Risk score {score} out of 100">'
        f'<circle cx="50" cy="50" r="{radius}" fill="none" stroke="rgba(128,128,128,0.22)" stroke-width="9"/>'
        f'<circle cx="50" cy="50" r="{radius}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round"'
        f' stroke-dasharray="{filled:.1f} {circumference:.1f}" transform="rotate(-90 50 50)"/>'
        f'<text x="50" y="48" text-anchor="middle" dominant-baseline="central" font-size="27" font-weight="800"'
        f' fill="{color}" font-family="Plus Jakarta Sans, Inter, sans-serif">{score}</text>'
        '<text x="50" y="69" text-anchor="middle" font-size="9.5" fill="currentColor" opacity="0.6"'
        ' font-family="Inter, sans-serif">out of 100</text></svg>'
    )


def banner_html(level):
    """A coloured strip with the verdict and one line of advice."""
    level = level if level in COLORS else "Medium"
    color = COLORS[level]
    return (
        f'<div class="pl-banner" style="border-left:5px solid {color};'
        f'background:linear-gradient(90deg,{color}2e,{color}0a)">'
        f'<div class="pl-banner-title" style="color:{color}">{BANNER_ICON[level]} {html.escape(TITLES[level])}</div>'
        f'<div class="pl-banner-text">{html.escape(BANNER_TEXT[level])}</div></div>'
    )


def factors_html(factors):
    """Diverging bars: red to the right raises the risk score, green to the left lowers it."""
    if not factors:
        return ""
    scale = max(10.0, max(abs(float(f["points"])) for f in factors))
    rows = []
    for f in factors:
        points = float(f["points"])
        width = min(50.0, abs(points) / scale * 50)
        raises = points > 0
        color = RAISE_COLOR if raises else LOWER_COLOR
        side = f"left:50%;width:{width:.1f}%" if raises else f"left:{50 - width:.1f}%;width:{width:.1f}%"
        rows.append(
            '<div class="pl-factor">'
            f'<div class="pl-factor-top"><span>{html.escape(str(f["label"]))}'
            f' <span class="pl-factor-val">{html.escape(str(f["value"]))}</span></span>'
            f'<span class="pl-factor-pts" style="color:{color}">{points:+.1f}</span></div>'
            '<div class="pl-track"><div class="pl-mid"></div>'
            f'<div class="pl-fill" style="{side};background:{color}"></div></div></div>'
        )
    legend = (
        '<div class="pl-legend"><span style="color:#22C55E">◀ lowers risk</span>'
        '<span style="color:#EF4444">raises risk ▶</span></div>'
    )
    return '<div class="pl-factors">' + "".join(rows) + legend + "</div>"


CSS = """
<style>
.pl-gauge { display: block; margin: 0 auto; }
.pl-banner { border-radius: 0.75rem; padding: 0.7rem 0.95rem; margin-bottom: 0.9rem; }
.pl-banner-title { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 800; font-size: 1.05rem; }
.pl-banner-text { font-size: 0.9rem; opacity: 0.9; margin-top: 0.15rem; }
.pl-factors { display: flex; flex-direction: column; gap: 0.55rem; margin: 0.25rem 0 0.5rem 0; }
.pl-factor-top { display: flex; justify-content: space-between; gap: 0.75rem; font-size: 0.86rem; }
.pl-factor-val { opacity: 0.6; }
.pl-factor-pts { font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap; }
.pl-track { position: relative; height: 8px; border-radius: 999px; background: rgba(128,128,128,0.16);
            margin-top: 0.25rem; overflow: hidden; }
.pl-mid { position: absolute; left: 50%; top: 0; bottom: 0; width: 2px; margin-left: -1px;
          background: rgba(128,128,128,0.55); }
.pl-fill { position: absolute; top: 0; bottom: 0; border-radius: 999px; }
.pl-legend { display: flex; justify-content: space-between; font-size: 0.75rem; opacity: 0.85; }
.pl-host { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 1.05rem;
           overflow-wrap: anywhere; }
</style>
"""
