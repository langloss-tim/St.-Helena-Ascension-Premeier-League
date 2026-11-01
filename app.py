"""
CONCACAF Confederation Cup -- Streamlit app.

The whole site is the cup bracket. cup.json holds every round; a match with
both scores set is final, and a round with no matches yet shows "TBD" slots
(its "size" says how many). To publish results, edit cup.json and bump
"updated".

A drawn match needs "pens": [home, away] or "winner": "<club>" so the bracket
knows who went through.

Run locally:  streamlit run app.py
"""

import html
import json
from pathlib import Path

import streamlit as st

CUP_FILE = Path(__file__).resolve().parent / "cup.json"

st.set_page_config(page_title="CONCACAF Confederation Cup", page_icon="🏆", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
:root{ --panel:#141a26; --panel2:#1a2232; --line:rgba(255,255,255,.10); --ink:#eef1f6;
       --muted:rgba(238,241,246,.55); --gold:#f2b632; --win:#2ecc71; }
html, body, [class*="st-"], .stMarkdown, p, span, div{ font-family:'Inter',-apple-system,"Segoe UI",Roboto,sans-serif; }
.block-container{ padding-top:1.6rem; max-width:1280px; }
.hero{ display:flex; align-items:center; gap:.9rem; margin-bottom:1.2rem; }
.hero-mark{ width:54px; height:54px; border-radius:14px; display:flex; align-items:center; justify-content:center;
            font-size:28px; background:linear-gradient(135deg,#f2b632,#b07a12); box-shadow:0 6px 18px rgba(242,182,50,.3); }
.hero-title{ font-size:2.3rem; font-weight:900; letter-spacing:-1px; line-height:1; margin:0; color:var(--ink); }
.hero-sub{ font-size:1rem; color:var(--muted); margin:.35rem 0 0; }
</style>
"""

BRACKET_CSS = """
<style>
.bracket-wrap{ overflow-x:auto; padding-bottom:.6rem; }
.bracket{ display:flex; gap:28px; min-width:1100px; }
.round{ flex:1 1 0; display:flex; flex-direction:column; min-width:190px; }
.round-name{ font-size:.78rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase;
             color:var(--gold); text-align:center; padding:.35rem 0; margin-bottom:.6rem;
             border-bottom:1px solid var(--line); }
.round-body{ flex:1; display:flex; flex-direction:column; justify-content:space-around; }
.round.first{ margin-right:18px; padding-right:28px; border-right:1px dashed var(--line); }
.round.first .round-body{ justify-content:flex-start; gap:14px; }
.pair{ flex:1; display:flex; flex-direction:column; justify-content:space-around; position:relative; }
.pair.joined::after{ content:""; position:absolute; right:-15px; top:25%; bottom:25%; width:14px;
                     border:2px solid var(--line); border-left:none; border-radius:0 6px 6px 0; }
.slot{ flex:1; display:flex; align-items:center; position:relative; padding:6px 0; }
.round.first .slot{ flex:0 0 auto; }
.round.fed .slot::before{ content:""; position:absolute; left:-15px; top:50%; width:14px; border-top:2px solid var(--line); }
.match{ width:100%; background:var(--panel); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
.side{ display:flex; justify-content:space-between; align-items:center; gap:.5rem;
       padding:.48rem .7rem; font-size:.92rem; color:var(--muted); }
.side + .side{ border-top:1px solid var(--line); }
.side .score{ font-weight:800; min-width:1.4rem; text-align:right; font-variant-numeric:tabular-nums; }
.side.won{ color:var(--ink); font-weight:700; background:linear-gradient(90deg,rgba(46,204,113,.14),transparent 70%); }
.side.won .score{ color:var(--win); }
.side.tbd{ font-style:italic; }
.pens{ font-size:.72rem; color:var(--muted); font-weight:600; margin-left:.25rem; }
.match.final{ border-color:rgba(242,182,50,.55); box-shadow:0 0 0 1px rgba(242,182,50,.2), 0 8px 22px rgba(0,0,0,.35); }
.champ{ margin-top:.8rem; text-align:center; font-size:.85rem; color:var(--muted); }
.champ b{ display:block; font-size:1.1rem; color:var(--gold); margin-top:.15rem; }
.through{ margin-top:1.6rem; }
.through h3{ font-size:1.05rem; font-weight:800; margin:0 0 .6rem; color:var(--ink); }
.chips{ display:flex; flex-wrap:wrap; gap:.5rem; }
.chip{ background:var(--panel2); border:1px solid var(--line); border-radius:999px; padding:.35rem .85rem;
       font-size:.9rem; font-weight:600; color:var(--ink); }
.updated{ margin-top:1.2rem; font-size:.8rem; color:var(--muted); }
</style>
"""


def load_cup():
    return json.loads(CUP_FILE.read_text(encoding="utf-8"))


def _e(s):
    return html.escape(str(s))


def is_final(m):
    return m.get("hs") is not None and m.get("as") is not None


def winner(m):
    """The club that went through, or None while the match is unplayed."""
    if not is_final(m):
        return None
    if m.get("winner"):
        return m["winner"]
    if m["hs"] != m["as"]:
        return m["home"] if m["hs"] > m["as"] else m["away"]
    pens = m.get("pens")
    if pens and pens[0] != pens[1]:
        return m["home"] if pens[0] > pens[1] else m["away"]
    return None


def _side(name, score, pens, won):
    if not name:
        return '<div class="side tbd"><span>TBD</span><span class="score"></span></div>'
    cls = "side won" if won else "side"
    pen = f'<span class="pens">({pens})</span>' if pens is not None else ""
    shown = "" if score is None else score
    return f'<div class="{cls}"><span>{_e(name)}</span><span class="score">{shown}{pen}</span></div>'


def match_html(m, final=False):
    m = m or {}
    w = winner(m) if m else None
    pens = m.get("pens") or [None, None]
    cls = "match final" if final else "match"
    return (
        f'<div class="{cls}">'
        + _side(m.get("home"), m.get("hs"), pens[0], w is not None and w == m.get("home"))
        + _side(m.get("away"), m.get("as"), pens[1], w is not None and w == m.get("away"))
        + "</div>"
    )


def _slots(rnd):
    """A round's matches padded with empty (TBD) slots up to its size."""
    ms = list(rnd.get("matches", []))
    size = max(rnd.get("size", len(ms)), len(ms))
    return ms + [None] * (size - len(ms))


def bracket_html(cup):
    rounds = cup["rounds"]
    first, knockout = rounds[0], rounds[1:]
    cols = []

    # Round 1 sits apart: who meets whom in the Round of 16 isn't set yet,
    # so it isn't wired into the tree.
    body = "".join(f'<div class="slot">{match_html(m)}</div>' for m in _slots(first))
    cols.append(f'<div class="round first"><div class="round-name">{_e(first["name"])}</div>'
                f'<div class="round-body">{body}</div></div>')

    for i, rnd in enumerate(knockout):
        slots = _slots(rnd)
        is_last = i == len(knockout) - 1
        fed = " fed" if i > 0 else ""
        if is_last:
            body = "".join(f'<div class="slot">{match_html(m, final=True)}</div>' for m in slots)
            champ = winner(slots[0]) if slots and slots[0] else None
            if champ:
                body += f'<div class="champ">Champions<b>🏆 {_e(champ)}</b></div>'
        else:
            pairs = [slots[j:j + 2] for j in range(0, len(slots), 2)]
            body = "".join(
                '<div class="pair joined">'
                + "".join(f'<div class="slot">{match_html(m)}</div>' for m in pair)
                + "</div>"
                for pair in pairs
            )
        cols.append(f'<div class="round{fed}"><div class="round-name">{_e(rnd["name"])}</div>'
                    f'<div class="round-body">{body}</div></div>')

    return BRACKET_CSS + f'<div class="bracket-wrap"><div class="bracket">{"".join(cols)}</div></div>'


def through_html(cup):
    """Clubs that won their game in the latest round with results."""
    rounds = cup["rounds"]
    for idx in range(len(rounds) - 1, -1, -1):
        played = [m for m in rounds[idx].get("matches", []) if is_final(m)]
        if not played:
            continue
        if idx + 1 >= len(rounds):
            return ""
        chips = "".join(f'<span class="chip">{_e(w)}</span>' for w in map(winner, played) if w)
        return (f'<div class="through"><h3>Through to the {_e(rounds[idx + 1]["name"])}</h3>'
                f'<div class="chips">{chips}</div></div>')
    return ""


def main():
    cup = load_cup()
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div class="hero-mark">🏆</div><div>'
        f'<p class="hero-title">{_e(cup["name"])}</p>'
        '<p class="hero-sub">Knockout bracket</p></div></div>',
        unsafe_allow_html=True,
    )
    page = bracket_html(cup) + through_html(cup)
    if cup.get("updated"):
        page += f'<div class="updated">Updated {_e(cup["updated"])}</div>'
    st.html(page)


main()
