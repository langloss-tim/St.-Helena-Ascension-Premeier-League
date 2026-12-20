"""
NFL Europe -- Streamlit app.

Everything comes from season.json: two divisions (West, East) of six teams,
and a list of matchweeks. Each matchweek has one game day per division with
its games ({"away", "home", "as", "hs"}). A game with both scores set is
final; leave them null for a game that hasn't been played. Standings are
worked out from the final games. To publish results, edit season.json and
bump "updated".

Run locally:  streamlit run app.py
"""

import html
import json
from datetime import date
from pathlib import Path

import streamlit as st

SEASON_FILE = Path(__file__).resolve().parent / "season.json"

st.set_page_config(page_title="NFL Europe", page_icon="🏈", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
:root{ --panel:#141a26; --panel2:#1a2232; --line:rgba(255,255,255,.10); --ink:#eef1f6;
       --muted:rgba(238,241,246,.55); --accent:#e4572e; --win:#2ecc71; }
html, body, [class*="st-"], .stMarkdown, p, span, div{ font-family:'Inter',-apple-system,"Segoe UI",Roboto,sans-serif; }
.block-container{ padding-top:1.6rem; max-width:1180px; }
.hero{ display:flex; align-items:center; gap:.9rem; margin-bottom:1.2rem; }
.hero-mark{ width:54px; height:54px; border-radius:14px; display:flex; align-items:center; justify-content:center;
            font-size:28px; background:linear-gradient(135deg,#e4572e,#8f2a10); box-shadow:0 6px 18px rgba(228,87,46,.3); }
.hero-title{ font-size:2.3rem; font-weight:900; letter-spacing:-1px; line-height:1; margin:0; color:var(--ink); }
.hero-sub{ font-size:1rem; color:var(--muted); margin:.35rem 0 0; }
</style>
"""

PAGE_CSS = """
<style>
.sec{ font-size:.8rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; color:var(--accent);
      margin:1.4rem 0 .6rem; }
.grid2{ display:grid; grid-template-columns:repeat(auto-fit,minmax(440px,1fr)); gap:18px; }
.card{ background:var(--panel); border:1px solid var(--line); border-radius:12px; overflow:hidden; }
.card-head{ padding:.7rem .9rem; font-weight:800; color:var(--ink); background:var(--panel2);
            border-bottom:1px solid var(--line); display:flex; justify-content:space-between; align-items:baseline; }
.card-head small{ font-weight:600; color:var(--muted); font-size:.8rem; }
table.st{ width:100%; border-collapse:collapse; font-size:.9rem; color:var(--ink); }
table.st th{ font-size:.72rem; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:.05em;
             padding:.5rem .45rem; text-align:right; border-bottom:1px solid var(--line); }
table.st td{ padding:.5rem .45rem; text-align:right; font-variant-numeric:tabular-nums;
             border-bottom:1px solid var(--line); }
table.st tr:last-child td{ border-bottom:none; }
table.st th.team, table.st td.team{ text-align:left; }
table.st td.pos{ color:var(--muted); width:1.6rem; text-align:center; }
table.st th.pos{ text-align:center; }
table.st td.pct{ font-weight:800; }
.pos-d{ color:var(--win); }
.neg-d{ color:#ff6b6b; }
.game{ display:flex; flex-direction:column; border-bottom:1px solid var(--line); }
.game:last-child{ border-bottom:none; }
.row{ display:flex; justify-content:space-between; align-items:center; padding:.45rem .9rem; color:var(--muted);
      font-size:.92rem; }
.row .at{ font-size:.72rem; font-weight:700; color:var(--muted); margin-right:.35rem; }
.row .score{ font-weight:800; font-variant-numeric:tabular-nums; min-width:1.8rem; text-align:right; }
.row.won{ color:var(--ink); font-weight:700; background:linear-gradient(90deg,rgba(46,204,113,.12),transparent 70%); }
.row.won .score{ color:var(--win); }
.row.tie{ color:var(--ink); }
.tag{ font-size:.68rem; font-weight:800; letter-spacing:.06em; color:var(--muted); padding:0 .9rem .45rem;
      text-transform:uppercase; }
.updated{ margin-top:1.4rem; font-size:.8rem; color:var(--muted); }
</style>
"""


def load_season():
    return json.loads(SEASON_FILE.read_text(encoding="utf-8"))


def _e(s):
    return html.escape(str(s))


def is_final(g):
    return g.get("hs") is not None and g.get("as") is not None


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d:%A}, {d:%B} {d.day}"


def standings(season, division):
    teams = season["divisions"][division]
    rec = {t: {"team": t, "w": 0, "l": 0, "t": 0, "pf": 0, "pa": 0} for t in teams}
    for wk in season["weeks"]:
        for day in wk["days"]:
            for g in day["games"]:
                if not is_final(g):
                    continue
                for me, ms, os_ in ((g["home"], g["hs"], g["as"]), (g["away"], g["as"], g["hs"])):
                    if me not in rec:
                        continue
                    r = rec[me]
                    r["pf"] += ms
                    r["pa"] += os_
                    r["w" if ms > os_ else "l" if ms < os_ else "t"] += 1
    rows = list(rec.values())
    for r in rows:
        gp = r["w"] + r["l"] + r["t"]
        r["pct"] = (r["w"] + 0.5 * r["t"]) / gp if gp else 0.0
        r["diff"] = r["pf"] - r["pa"]
    rows.sort(key=lambda r: (-r["pct"], -r["diff"], -r["pf"], r["team"]))
    return rows


def pct_str(p):
    return "1.000" if p >= 1 else f"{p:.3f}"[1:]


def standings_html(season, division):
    body = ""
    for i, r in enumerate(standings(season, division), 1):
        d = r["diff"]
        dcls = "pos-d" if d > 0 else "neg-d" if d < 0 else ""
        dtxt = f"+{d}" if d > 0 else str(d)
        body += (f'<tr><td class="pos">{i}</td><td class="team">{_e(r["team"])}</td>'
                 f'<td>{r["w"]}</td><td>{r["l"]}</td><td>{r["t"]}</td>'
                 f'<td class="pct">{pct_str(r["pct"])}</td>'
                 f'<td>{r["pf"]}</td><td>{r["pa"]}</td><td class="{dcls}">{dtxt}</td></tr>')
    return (f'<div class="card"><div class="card-head">{_e(division)} Division</div>'
            '<table class="st"><thead><tr><th class="pos">#</th><th class="team">Team</th>'
            '<th>W</th><th>L</th><th>T</th><th>Pct</th><th>PF</th><th>PA</th><th>Diff</th>'
            f'</tr></thead><tbody>{body}</tbody></table></div>')


def _row(name, score, cls, at=False):
    lead = '<span class="at">@</span>' if at else ""
    shown = "" if score is None else score
    return f'<div class="row {cls}"><span>{lead}{_e(name)}</span><span class="score">{shown}</span></div>'


def game_html(g):
    a_cls = h_cls = tag = ""
    if is_final(g):
        if g["as"] > g["hs"]:
            a_cls = "won"
        elif g["hs"] > g["as"]:
            h_cls = "won"
        else:
            a_cls = h_cls = "tie"
        tag = '<div class="tag">Final' + (" · Tie" if g["as"] == g["hs"] else "") + "</div>"
    return ('<div class="game">'
            + _row(g["away"], g.get("as"), a_cls)
            + _row(g["home"], g.get("hs"), h_cls, at=True)
            + tag + "</div>")


def week_html(wk):
    cards = ""
    for day in wk["days"]:
        games = "".join(game_html(g) for g in day["games"])
        cards += (f'<div class="card"><div class="card-head">{_e(day["division"])} Division'
                  f'<small>{_e(nice_date(day["date"]))}</small></div>{games}</div>')
    return f'<div class="sec">{_e(wk["name"])}</div><div class="grid2">{cards}</div>'


def main():
    season = load_season()
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div class="hero-mark">🏈</div><div>'
        f'<p class="hero-title">{_e(season["name"])}</p>'
        '<p class="hero-sub">Standings &amp; results</p></div></div>',
        unsafe_allow_html=True,
    )
    page = PAGE_CSS
    page += '<div class="sec">Standings</div><div class="grid2">'
    page += "".join(standings_html(season, d) for d in season["divisions"])
    page += "</div>"
    page += "".join(week_html(wk) for wk in reversed(season["weeks"]))
    if season.get("updated"):
        page += f'<div class="updated">Updated {_e(season["updated"])}</div>'
    st.html(page)


main()
