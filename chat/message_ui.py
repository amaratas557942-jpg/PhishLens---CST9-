"""Inline component that draws a message body and link preview cards.

User text reaches the browser as data only. The JS builds the DOM with
createElement and textContent, never innerHTML. Only a Low link gets an href.
"""
import streamlit as st

# The JS only replaces the content of this node, so the injected CSS stays.
HTML = '<div class="root"></div>'

CSS = """
.root { font-family: var(--st-font); color: var(--st-text-color); line-height: 1.55; }
.root.mine { color: #ffffff; }
.body { white-space: pre-wrap; overflow-wrap: anywhere; text-align: left; }
.lnk { background: none; border: none; padding: 0; margin: 0; font: inherit; color: var(--st-link-color);
       text-decoration: underline; cursor: pointer; overflow-wrap: anywhere; display: inline; text-align: inherit; }
.mine .lnk { color: #ffffff; text-decoration-color: rgba(255, 255, 255, 0.7); }
.cards { display: flex; flex-direction: column; gap: 0.5rem; }
.cards:not(:empty) { margin-top: 0.6rem; }
.card { display: flex; align-items: center; gap: 0.7rem; width: 100%; min-width: min(16rem, 62vw); box-sizing: border-box;
        text-align: left; font: inherit; color: var(--st-text-color); text-decoration: none; cursor: pointer;
        padding: 0.55rem 0.8rem 0.55rem 0.6rem; border-radius: 0.8rem; border: 1px solid var(--st-border-color);
        background: var(--st-background-color); transition: transform 0.15s, box-shadow 0.15s; }
.card:hover { transform: translateY(-1px); box-shadow: 0 6px 18px rgba(0, 0, 0, 0.18); }
.card.Low { border-color: rgba(34, 197, 94, 0.55); }
.card.Medium { border-color: rgba(245, 158, 11, 0.6); }
.card.High { border-color: rgba(239, 68, 68, 0.75); animation: pulse 2.2s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.0); }
                   50% { box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.22); } }
@media (prefers-reduced-motion: reduce) { .card.High { animation: none; } .card:hover { transform: none; } }
.ring { flex: none; width: 42px; height: 42px; }
.info { display: flex; flex-direction: column; min-width: 0; flex: 1; }
.host, .path { display: block; overflow-wrap: anywhere; }
.host { font-weight: 700; }
.path { font-size: 0.85em; opacity: 0.7; }
.foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.2rem 0.75rem;
        margin-top: 0.25rem; }
.badge { display: inline-block; padding: 0.1rem 0.55rem; border-radius: 999px; font-size: 0.75em; font-weight: 600;
         white-space: nowrap; }
.badge.Low { background: rgba(34, 197, 94, 0.16); color: #16a34a; }
.badge.Medium { background: rgba(245, 158, 11, 0.18); color: #d97706; }
.badge.High { background: rgba(239, 68, 68, 0.16); color: #ef4444; }
.hint { font-size: 0.75em; opacity: 0.65; white-space: nowrap; }
.time { font-size: 0.72em; opacity: 0.6; margin-top: 0.3rem; }
.time.right { text-align: right; }
.mine .time { opacity: 0.8; }
"""

JS = """
export default function ({ data, parentElement, setTriggerValue }) {
  const SAFE = /^https?:\\/\\//i;
  const SVG = 'http://www.w3.org/2000/svg';
  const RING = { Low: '#22C55E', Medium: '#F59E0B', High: '#EF4444' };

  // A small ring gauge. Only a clamped integer and fixed colours are used.
  function ring(level, score) {
    const svg = document.createElementNS(SVG, 'svg');
    svg.setAttribute('viewBox', '0 0 42 42');
    svg.setAttribute('class', 'ring');
    const r = 17, c = 2 * Math.PI * r;
    const known = Number.isInteger(score);
    const value = known ? Math.max(0, Math.min(100, score)) : 0;
    const back = document.createElementNS(SVG, 'circle');
    const front = document.createElementNS(SVG, 'circle');
    for (const el of [back, front]) {
      el.setAttribute('cx', '21'); el.setAttribute('cy', '21'); el.setAttribute('r', String(r));
      el.setAttribute('fill', 'none'); el.setAttribute('stroke-width', '4.5');
    }
    back.setAttribute('stroke', 'rgba(128,128,128,0.25)');
    front.setAttribute('stroke', RING[level] || RING.Medium);
    front.setAttribute('stroke-linecap', 'round');
    front.setAttribute('stroke-dasharray', (c * value / 100).toFixed(1) + ' ' + c.toFixed(1));
    front.setAttribute('transform', 'rotate(-90 21 21)');
    const label = document.createElementNS(SVG, 'text');
    label.setAttribute('x', '21'); label.setAttribute('y', '21');
    label.setAttribute('text-anchor', 'middle'); label.setAttribute('dominant-baseline', 'central');
    label.setAttribute('font-size', '12'); label.setAttribute('font-weight', '800');
    label.setAttribute('fill', RING[level] || RING.Medium);
    label.textContent = known ? String(value) : '?';
    svg.append(back, front, label);
    return svg;
  }

  function linkEl(item, cls) {
    let el;
    if (item.href && SAFE.test(item.href)) {
      el = document.createElement('a');
      el.href = item.href;
      el.target = '_blank';
      el.rel = 'noopener noreferrer';
    } else {
      el = document.createElement('button');
      el.type = 'button';
      el.addEventListener('click', () => setTriggerValue('open', item.url));
    }
    el.className = cls;
    return el;
  }

  function part(cls, text) {
    const el = document.createElement('span');
    el.className = cls;
    el.textContent = text;
    return el;
  }

  const body = document.createElement('div');
  body.className = 'body';
  for (const seg of data.segments) {
    if (seg.kind === 'link') {
      const el = linkEl(seg, 'lnk');
      el.textContent = seg.text;
      body.appendChild(el);
    } else {
      body.appendChild(document.createTextNode(seg.text));
    }
  }

  const cards = document.createElement('div');
  cards.className = 'cards';
  for (const card of data.cards) {
    const el = linkEl(card, 'card ' + card.level);
    el.appendChild(ring(card.level, card.score));
    const info = document.createElement('span');
    info.className = 'info';
    info.appendChild(part('host', card.host));
    if (card.path && card.path !== '/') info.appendChild(part('path', card.path));
    const foot = document.createElement('span');
    foot.className = 'foot';
    foot.append(part('badge ' + card.level, card.badge),
                part('hint', card.href ? 'Opens in a new tab \u2197' : 'Tap to see why'));
    info.appendChild(foot);
    el.appendChild(info);
    cards.appendChild(el);
  }

  const children = [body, cards];
  if (data.time) {
    children.push(part('time' + (data.align === 'right' ? ' right' : ''), data.time));
  }
  const root = parentElement.querySelector('.root');
  root.className = data.align === 'right' ? 'root mine' : 'root';
  root.replaceChildren(...children);
}
"""

message_body = st.components.v2.component("phishlens_message", html=HTML, css=CSS, js=JS)
