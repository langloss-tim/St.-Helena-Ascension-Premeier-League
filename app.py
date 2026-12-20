"""
NFL Europe -- Streamlit app.

season.json holds the divisions and every matchweek (Tue-Mon windows; "bye":
true weeks have no games). Each game has an id, a kickoff (Eastern time) and
the two teams. A game with "as"/"hs" set is a hand-entered final; every other
game kicks off at its time and is simulated live by sim.py.

Pages: Matches (Live / Upcoming / Finished), Standings, Teams.

Run locally:  streamlit run app.py
"""

import html
import importlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import sim

sim = importlib.reload(sim)   # Streamlit Cloud keeps old modules after a push

SEASON_FILE = Path(__file__).resolve().parent / "season.json"

st.set_page_config(page_title="NFL Europe", page_icon="🏈", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{ --bg:#08080f; --glass:rgba(255,255,255,.045); --glass2:rgba(255,255,255,.07); --line:rgba(255,255,255,.08);
       --ink:#f5f5fa; --muted:#8b8ba3; --accent:#ff5a36; --accent2:#ff2d87; --win:#34e89e; --loss:#ff6b81;
       --live:#ff3b5c; --west:#38bdf8; --east:#a78bfa; --gold:#fbbf24; }
html, body, [class*="st-"], .stMarkdown, p, span, div, button, input{ font-family:'Plus Jakarta Sans',-apple-system,"Segoe UI",Roboto,sans-serif !important; }
.stApp{ background:
   radial-gradient(900px 500px at 0% -5%,rgba(255,45,135,.16),transparent 60%),
   radial-gradient(900px 500px at 100% -5%,rgba(56,189,248,.13),transparent 60%), var(--bg) fixed; }
[data-testid="stHeader"]{ background:transparent; }
.block-container{ padding-top:2rem; max-width:1180px; }
/* pill navigation */
[data-testid="stButtonGroup"] button{ border:1px solid var(--line) !important; border-radius:999px !important; background:var(--glass) !important; margin-right:6px;
   color:var(--muted) !important; font-weight:700 !important; padding:.45rem 1.15rem !important; box-shadow:none !important; }
[data-testid="stButtonGroup"] button:hover{ color:var(--ink) !important; }
[data-testid="stButtonGroup"] button[data-testid$="Active"]{ background:linear-gradient(135deg,var(--accent),var(--accent2)) !important;
   color:#fff !important; box-shadow:0 6px 20px rgba(255,45,135,.35) !important; }
[data-testid="stButtonGroup"] button[data-testid$="Active"] *{ color:#fff !important; }
[data-testid="stSelectbox"] > div > div{ border-radius:14px !important; background:var(--glass) !important; border:1px solid var(--line) !important; }
/* hero */
.hero{ position:relative; overflow:hidden; display:flex; align-items:center; gap:1.2rem; padding:1.6rem 1.8rem; margin-bottom:1.2rem;
       border-radius:24px; border:1px solid var(--line);
       background:linear-gradient(120deg,rgba(255,90,54,.22),rgba(255,45,135,.16) 45%,rgba(56,189,248,.14)); }
.hero::after{ content:""; position:absolute; right:-80px; top:-80px; width:280px; height:280px; border-radius:50%;
       background:radial-gradient(circle,rgba(255,255,255,.12),transparent 70%); }
.hero-mark{ width:64px; height:64px; border-radius:20px; display:flex; align-items:center; justify-content:center; font-size:32px;
            background:linear-gradient(135deg,var(--accent),var(--accent2)); box-shadow:0 10px 30px rgba(255,45,135,.4); flex:none; }
.hero-title{ font-size:2.6rem; font-weight:800; letter-spacing:-.04em; line-height:1.05; color:var(--ink); }
.hero-sub{ display:flex; gap:.5rem; flex-wrap:wrap; margin-top:.55rem; }
.chip{ font-size:.78rem; font-weight:700; padding:.28rem .7rem; border-radius:999px; background:rgba(255,255,255,.09); color:var(--ink); }
.chip.live{ background:var(--live); color:#fff; }
.chip.live::before{ content:""; display:inline-block; width:7px; height:7px; border-radius:50%; background:#fff; margin-right:.4rem; vertical-align:1px;
                    animation:blink 1.2s infinite; }
@keyframes blink{ 50%{ opacity:.25; } }
</style>
"""

PAGE_CSS = """
<style>
.sec{ display:flex; align-items:center; gap:.7rem; flex-wrap:wrap; margin:1.8rem 0 .8rem;
      font-size:1.35rem; font-weight:800; letter-spacing:-.02em; color:var(--ink); }
.sec small{ font-size:.75rem; font-weight:700; color:var(--muted); background:var(--glass2); padding:.25rem .65rem; border-radius:999px; letter-spacing:0; }
.grid2{ display:grid; grid-template-columns:repeat(auto-fit,minmax(440px,1fr)); gap:18px; }
.grid3{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); gap:16px; }
.card{ background:var(--glass); border:1px solid var(--line); border-radius:20px; overflow:hidden;
       backdrop-filter:blur(12px); transition:transform .18s ease, border-color .18s ease, background .18s ease; }
.card:hover{ transform:translateY(-3px); border-color:rgba(255,255,255,.16); background:var(--glass2); }
.card.d-West{ --dc:var(--west); } .card.d-East{ --dc:var(--east); }
.card.live{ border-color:rgba(255,59,92,.6); box-shadow:0 0 0 1px rgba(255,59,92,.35),0 12px 40px rgba(255,59,92,.22); }
.card-head{ padding:.85rem 1.1rem .35rem; font-size:.78rem; font-weight:600; color:var(--muted);
            display:flex; justify-content:space-between; align-items:center; gap:.5rem; }
.card-head b{ color:var(--ink); font-size:1.05rem; font-weight:800; }
.dv{ font-weight:800; color:var(--dc,var(--ink)); }
.dv::before{ content:""; display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--dc,var(--accent)); margin-right:.4rem; vertical-align:1px; }
.badge{ font-size:.72rem; font-weight:700; padding:.25rem .65rem; border-radius:999px; background:var(--glass2); color:var(--ink); white-space:nowrap; }
.badge.final{ color:var(--muted); }
.badge.live{ background:var(--live); color:#fff; }
.badge.live::before{ content:""; display:inline-block; width:6px; height:6px; border-radius:50%; background:#fff; margin-right:.35rem; vertical-align:1px; animation:blink 1.2s infinite; }
@keyframes blink{ 50%{ opacity:.25; } }
.logo{ width:34px; height:34px; border-radius:11px; flex:none; display:inline-flex; align-items:center; justify-content:center;
       font-size:.64rem; font-weight:800; letter-spacing:.02em; color:#fff; text-shadow:0 1px 2px rgba(0,0,0,.35);
       background:linear-gradient(135deg,var(--c1) 45%,var(--c2)); box-shadow:inset 0 0 0 1px rgba(255,255,255,.15); }
.logo.sm{ width:26px; height:26px; border-radius:8px; font-size:.55rem; }
.tm{ display:inline-flex; align-items:center; gap:.7rem; min-width:0; }
.tm .nm{ white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.row{ display:flex; justify-content:space-between; align-items:center; padding:.5rem 1.1rem; color:var(--muted); font-size:.98rem; font-weight:600; }
.row:last-of-type{ padding-bottom:.9rem; }
.row .at{ font-size:.62rem; font-weight:800; color:var(--muted); margin-left:-.35rem; flex:none; letter-spacing:.04em; }
.row .score{ font-size:1.45rem; font-weight:800; font-variant-numeric:tabular-nums; min-width:2.2rem; text-align:right; color:var(--muted); letter-spacing:-.02em; }
.row.won, .row.ink{ color:var(--ink); }
.row.won .score, .row.ink .score{ color:var(--ink); }
.row.won .score::after{ content:"◂"; font-size:.8rem; color:var(--win); margin-left:.3rem; vertical-align:3px; }
.sit{ margin:.1rem 1.1rem .9rem; padding:.55rem .8rem; border-radius:12px; font-size:.88rem; font-weight:800; color:var(--ink);
      background:linear-gradient(90deg,rgba(255,90,54,.18),rgba(255,45,135,.10)); border:1px solid rgba(255,90,54,.3);
      font-variant-numeric:tabular-nums; }
.sit .ball{ margin-right:.45rem; }
.poss{ color:var(--accent); font-size:.7rem; margin-left:.1rem; flex:none; }
.plays{ border-top:1px solid var(--line); padding:.55rem 1.1rem .7rem; font-size:.8rem; color:var(--muted); }
.plays summary{ cursor:pointer; font-weight:700; padding:.1rem 0; list-style:none; }
.plays summary::after{ content:" ›"; }
.play{ display:flex; gap:.6rem; padding:.22rem 0; }
.play .when{ min-width:4.6rem; font-variant-numeric:tabular-nums; }
.play .what{ flex:1; color:var(--ink); }
.play .sc{ font-variant-numeric:tabular-nums; font-weight:700; }
.empty{ color:var(--muted); padding:1.4rem; text-align:center; background:var(--glass); border-radius:20px; border:1px solid var(--line); }
.byes{ font-size:.82rem; color:var(--muted); margin:.7rem 0 0; }
.byebox{ background:var(--glass); border:1px dashed rgba(255,255,255,.15); border-radius:20px; padding:1.1rem; color:var(--muted); text-align:center; }
table.st{ width:100%; border-collapse:collapse; font-size:.92rem; color:var(--ink); }
table.st th{ font-size:.72rem; font-weight:700; color:var(--muted); padding:.55rem .5rem; text-align:right; }
table.st td{ padding:.55rem .5rem; text-align:right; font-variant-numeric:tabular-nums; font-weight:600; }
table.st tbody tr{ border-top:1px solid var(--line); transition:background .15s; }
table.st tbody tr:hover{ background:rgba(255,255,255,.04); }
table.st th.team, table.st td.team{ text-align:left; }
table.st td.pos{ color:var(--muted); width:2rem; text-align:center; font-weight:800; }
table.st th.pos{ text-align:center; }
table.st td.pct{ font-weight:800; }
table.st tbody tr:nth-child(-n+2) td.pos{ color:var(--dc,var(--accent)); }
table.st th:first-child, table.st td:first-child{ padding-left:1rem; } table.st th:last-child, table.st td:last-child{ padding-right:1.1rem; }
.pos-d{ color:var(--win); } .neg-d{ color:var(--loss); }
.record{ display:flex; gap:.5rem; flex-wrap:wrap; margin:.2rem 0 1rem; }
.stat{ background:var(--glass); border:1px solid var(--line); border-radius:16px; padding:.7rem 1rem; min-width:7.5rem; }
.stat b{ display:block; font-size:1.5rem; font-weight:800; color:var(--ink); letter-spacing:-.02em; }
.stat span{ font-size:.75rem; color:var(--muted); font-weight:600; }
.trow{ display:grid; grid-template-columns:6.8rem 7.6rem 1fr 7.5rem; white-space:nowrap; gap:.7rem; align-items:center;
       padding:.7rem 1.1rem; border-top:1px solid var(--line); font-size:.92rem; color:var(--ink); font-weight:600; }
.card > .trow:first-child, .card-head + .trow{ border-top:none; }
.trow .mw{ color:var(--muted); font-size:.8rem; font-weight:700; }
.trow .res{ justify-self:end; font-weight:800; font-variant-numeric:tabular-nums; font-size:.85rem; padding:.22rem .6rem; border-radius:999px; background:var(--glass2); }
.res.W{ color:#06281a; background:var(--win) !important; } .res.L{ color:#2b0710; background:var(--loss) !important; }
.res.T{ color:var(--ink); } .res.live{ color:#fff; background:var(--live) !important; }
.trow.bye{ color:var(--muted); font-style:normal; }
.updated{ margin-top:1.8rem; font-size:.78rem; color:var(--muted); }
</style>
"""


def _e(s):
    return html.escape(str(s))


@st.cache_data
def _load(mtime):
    return json.loads(SEASON_FILE.read_text(encoding="utf-8"))


def load_season():
    season = json.loads(json.dumps(_load(SEASON_FILE.stat().st_mtime)))
    tz = ZoneInfo(season.get("timezone", "America/New_York"))
    for wk in season["weeks"]:
        for g in wk["games"]:
            g["kickoff_dt"] = datetime.fromisoformat(g["kickoff"]).replace(tzinfo=tz)
    season["tz"] = tz
    return season


def compute(season, now):
    """Attach the live state to every game; return the flat list."""
    rate = sim.ratings(season)
    games = []
    for wk in season["weeks"]:
        for g in wk["games"]:
            g["week"] = wk["name"]
            g["state"] = sim.state(g, rate, now)
            games.append(g)
    return games


def ko_text(g, with_day=True):
    d = g["kickoff_dt"]
    t = f"{d:%I:%M %p}".lstrip("0") + " ET"
    return f"{d:%a %b} {d.day} · {t}" if with_day else t


def week_range(wk):
    a, b = datetime.fromisoformat(wk["start"]), datetime.fromisoformat(wk["end"])
    return f"{a:%b} {a.day} – {b:%b} {b.day}, {b.year}"


# ---------------------------------------------------------------- game cards

TEAM_COLORS = {
    "Edinburgh Scottish Claymores": ("#1d4ed8", "#60a5fa"),
    "London Monarchs": ("#dc2626", "#1e3a8a"),
    "Barcelona Dragons": ("#0284c7", "#facc15"),
    "Thonon Black Panthers": ("#18181b", "#71717a"),
    "Amsterdam Admirals": ("#f97316", "#1e40af"),
    "Amay Atomics": ("#16a34a", "#a3e635"),
    "Berlin Thunder": ("#7c3aed", "#f59e0b"),
    "Frankfurt Galaxy": ("#6d28d9", "#06b6d4"),
    "Graz Giants": ("#047857", "#eab308"),
    "Moscow Patriots": ("#be123c", "#f59e0b"),
    "Rhein Fire": ("#ea580c", "#dc2626"),
    "Hamburg Sea Devils": ("#0f766e", "#e11d48"),
}


def logo(name, small=False):
    c1, c2 = TEAM_COLORS.get(name, ("#475569", "#94a3b8"))
    ab = name.split()[0][:3].upper()
    return f'<span class="logo{" sm" if small else ""}" style="--c1:{c1};--c2:{c2}">{_e(ab)}</span>'


def team_tag(name, small=False):
    return f'<span class="tm">{logo(name, small)}<span class="nm">{_e(name)}</span></span>'


def _row(name, score, won, ink, at=False, ball=False):
    cls = "won" if won else "ink" if ink else ""
    shown = "" if score is None else score
    tag = f'<span class="tm">{logo(name)}<span class="nm">{_e(name)}</span>{"<span class=at>HOME</span>" if at else ""}{"<span class=poss>●</span>" if ball else ""}</span>'
    return f'<div class="row {cls}">{tag}<span class="score">{shown}</span></div>'


def plays_html(g, open_=False):
    """Scoring plays: shown open (newest first) for a live game, folded away for a final."""
    plays = g["state"]["plays"]
    if plays is None:
        return ""
    if not plays:
        if g["state"]["status"] != "live":
            return ""
        return '<div class="plays"><div class="play"><span class="what">No scoring yet</span></div></div>'
    ordered = reversed(plays) if open_ else plays
    inner = "".join(
        f'<div class="play"><span class="when">Q{p["q"]} {p["clock"]}</span>'
        f'<span class="what">{_e(p["team"])} — {_e(p["text"])}</span>'
        f'<span class="sc">{p["as"]}–{p["hs"]}</span></div>'
        for p in ordered
    )
    if open_:
        return f'<div class="plays">{inner}</div>'
    return f'<details class="plays"><summary>Scoring summary</summary>{inner}</details>'


def game_card(g):
    s = g["state"]
    st_ = s["status"]
    a_won = h_won = False
    if st_ == "final":
        a_won, h_won = s["as"] > s["hs"], s["hs"] > s["as"]
    ink = st_ == "live" or (st_ == "final" and s["as"] == s["hs"])
    if st_ == "live":
        badge = f'<span class="badge live">{_e(s["label"])}</span>'
    elif st_ == "final":
        badge = '<span class="badge final">Final' + (" · Tie" if s["as"] == s["hs"] else "") + "</span>"
    else:
        badge = f'<span class="badge">{_e(ko_text(g, with_day=False))}</span>'
    d = g["kickoff_dt"]
    when = f"{d:%a %b} {d.day}" if st_ == "upcoming" else ko_text(g)
    head = f'<div class="card-head"><span><span class="dv">{_e(g["division"])}</span> · {_e(when)}</span>{badge}</div>'
    ball = (s.get("sit") or {}).get("team")
    sit = (f'<div class="sit"><span class="ball">🏈</span>{_e(s["sit"]["text"])}</div>'
           if st_ == "live" and s.get("sit") and "Halftime" not in s["label"] else "")
    body = (_row(g["away"], s["as"], a_won, ink, ball=ball == g["away"])
            + _row(g["home"], s["hs"], h_won, ink, at=True, ball=ball == g["home"]) + sit
            + plays_html(g, open_=st_ == "live"))
    return f'<div class="card d-{_e(g["division"])}{" live" if st_ == "live" else ""}">{head}{body}</div>'


def byes_line(season, wk):
    playing = {x for g in wk["games"] for x in (g["away"], g["home"])}
    out = [t for teams in season["divisions"].values() for t in teams if t not in playing]
    return f'<div class="byes">Bye: {", ".join(_e(t) for t in out)}</div>' if out else ""


# ---------------------------------------------------------------- pages

def page_live(season, games):
    live = [g for g in games if g["state"]["status"] == "live"]
    if not live:
        nxt = min((g for g in games if g["state"]["status"] == "upcoming"), key=lambda g: g["kickoff_dt"], default=None)
        msg = "No games on right now."
        if nxt:
            msg += f' Next kickoff: <b>{_e(nxt["away"])} at {_e(nxt["home"])}</b>, {_e(ko_text(nxt))}.'
        return f'<div class="empty">{msg}</div>'
    return '<div class="grid3">' + "".join(game_card(g) for g in live) + "</div>"


def page_upcoming(season, games):
    out = ""
    for wk in season["weeks"]:
        if wk["bye"]:
            if datetime.fromisoformat(wk["end"]).date() >= season["now"].date():
                out += (f'<div class="sec">Bye week<small>{_e(week_range(wk))}</small></div>'
                        '<div class="byebox">No games this week — every team is off.</div>')
            continue
        ups = [g for g in wk["games"] if g["state"]["status"] == "upcoming"]
        if not ups:
            continue
        out += f'<div class="sec">{_e(wk["name"])}<small>{_e(week_range(wk))}</small></div>'
        out += '<div class="grid3">' + "".join(game_card(g) for g in ups) + "</div>" + byes_line(season, wk)
    return out or '<div class="empty">No more games this regular season. Playoffs to come.</div>'


def page_finished(season, games):
    out = ""
    for wk in reversed(season["weeks"]):
        done = [g for g in wk["games"] if g["state"]["status"] == "final"]
        if not done:
            continue
        done.sort(key=lambda g: g["kickoff_dt"], reverse=True)
        out += f'<div class="sec">{_e(wk["name"])}<small>{_e(week_range(wk))}</small></div>'
        out += '<div class="grid3">' + "".join(game_card(g) for g in done) + "</div>"
    return out or '<div class="empty">No finished games yet.</div>'


def standings(season, games, division):
    teams = season["divisions"][division]
    rec = {t: {"team": t, "w": 0, "l": 0, "t": 0, "pf": 0, "pa": 0} for t in teams}
    for g in games:
        s = g["state"]
        if s["status"] != "final":
            continue
        for me, ms, os_ in ((g["home"], s["hs"], s["as"]), (g["away"], s["as"], s["hs"])):
            if me in rec:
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


def page_standings(season, games):
    cards = ""
    for division in season["divisions"]:
        body = ""
        for i, r in enumerate(standings(season, games, division), 1):
            d = r["diff"]
            dcls = "pos-d" if d > 0 else "neg-d" if d < 0 else ""
            body += (f'<tr><td class="pos">{i}</td><td class="team">{team_tag(r["team"], True)}</td>'
                     f'<td>{r["w"]}</td><td>{r["l"]}</td><td>{r["t"]}</td><td class="pct">{pct_str(r["pct"])}</td>'
                     f'<td>{r["pf"]}</td><td>{r["pa"]}</td><td class="{dcls}">{f"+{d}" if d > 0 else d}</td></tr>')
        cards += (f'<div class="card d-{_e(division)}"><div class="card-head"><b>{_e(division)} Division</b></div>'
                  '<table class="st"><thead><tr><th class="pos">#</th><th class="team">Team</th>'
                  '<th>W</th><th>L</th><th>T</th><th>Pct</th><th>PF</th><th>PA</th><th>Diff</th>'
                  f'</tr></thead><tbody>{body}</tbody></table></div>')
    note = '<div class="byes">Final games only. A tie counts as half a win; then point differential, then points scored.</div>'
    return f'<div class="grid2" style="margin-top:.8rem">{cards}</div>{note}'


def page_team(season, games, team):
    division = next(d for d, ts in season["divisions"].items() if team in ts)
    row = next(r for r in standings(season, games, division) if r["team"] == team)
    place = [r["team"] for r in standings(season, games, division)].index(team) + 1
    rec = f'{row["w"]}-{row["l"]}' + (f'-{row["t"]}' if row["t"] else "")
    nth = f'{place}{"st" if place == 1 else "nd" if place == 2 else "rd" if place == 3 else "th"}'
    out = (f'<div class="sec">{logo(team)}{_e(team)}<small>{_e(division)} Division</small></div>'
           f'<div class="record"><div class="stat"><b>{rec}</b><span>Record</span></div>'
           f'<div class="stat"><b>{nth}</b><span>in the {_e(division)}</span></div>'
           f'<div class="stat"><b>{row["pf"]}</b><span>Points scored</span></div>'
           f'<div class="stat"><b>{row["pa"]}</b><span>Points allowed</span></div></div>'
           f'<div class="card d-{_e(division)}">')
    for wk in season["weeks"]:
        g = next((g for g in wk["games"] if team in (g["home"], g["away"])), None)
        if g is None:
            out += f'<div class="trow bye"><span class="mw">{_e(wk["name"])}</span><span>{_e(week_range(wk).rsplit(",", 1)[0])}</span><span>Bye</span><span></span></div>'
            continue
        home = g["home"] == team
        opp = g["away"] if home else g["home"]
        s = g["state"]
        if s["status"] == "final":
            mine, theirs = (s["hs"], s["as"]) if home else (s["as"], s["hs"])
            wl = "W" if mine > theirs else "L" if mine < theirs else "T"
            res = f'<span class="res {wl}">{wl} {mine}–{theirs}</span>'
        elif s["status"] == "live":
            mine, theirs = (s["hs"], s["as"]) if home else (s["as"], s["hs"])
            res = f'<span class="res live">● {mine}–{theirs} · {_e(s["label"])}</span>'
        else:
            res = f'<span class="res" style="color:var(--muted);font-weight:600">{_e(ko_text(g, with_day=False))}</span>'
        d = g["kickoff_dt"]
        out += (f'<div class="trow"><span class="mw">{_e(wk["name"])}</span><span>{d:%a %b} {d.day}</span>'
                f'<span class="tm"><span class="mw" style="min-width:1.3rem">{"vs" if home else "at"}</span>{logo(opp, True)}<span class="nm">{_e(opp)}</span></span>{res}</div>')
    return out + "</div>"


def page_teams(season, games):
    cards = ""
    for division, teams in season["divisions"].items():
        rows = {r["team"]: r for r in standings(season, games, division)}
        body = "".join(
            f'<div class="trow" style="grid-template-columns:1fr auto">{team_tag(t)}'
            f'<span class="mw">{rows[t]["w"]}-{rows[t]["l"]}-{rows[t]["t"]}</span></div>' for t in teams)
        cards += f'<div class="card d-{_e(division)}"><div class="card-head"><b>{_e(division)} Division</b></div>{body}</div>'
    return f'<div class="grid2">{cards}</div>'


# ---------------------------------------------------------------- layout

@st.fragment(run_every=10)
def live_view():
    season, games = _snapshot()
    st.html(PAGE_CSS + page_live(season, games))


def _snapshot():
    season = load_season()
    now = datetime.now(season["tz"])
    season["now"] = now
    return season, compute(season, now)


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    season, games = _snapshot()
    n_live = sum(g["state"]["status"] == "live" for g in games)
    st.markdown(
        '<div class="hero"><div class="hero-mark">🏈</div><div>'
        f'<div class="hero-title">{_e(season["name"])}</div>'
        '<div class="hero-sub"><span class="chip">2026–27 Regular Season</span><span class="chip">12 Teams · 2 Divisions</span>'
        + (f'<span class="chip live">{n_live} Live now</span>' if n_live else "") + '</div></div></div>',
        unsafe_allow_html=True,
    )
    page = st.segmented_control("Page", ["Matches", "Standings", "Teams"], default="Matches",
                                key="page", label_visibility="collapsed") or "Matches"

    if page == "Matches":
        live_label = f"Live ({n_live})" if n_live else "Live"
        sub = st.segmented_control("Matches", [live_label, "Upcoming", "Finished"],
                                   default=live_label if n_live else "Upcoming",
                                   key=f"matches_{bool(n_live)}", label_visibility="collapsed")
        sub = (sub or "Upcoming").split(" ")[0]
        if sub == "Live":
            live_view()
        elif sub == "Upcoming":
            st.html(PAGE_CSS + page_upcoming(season, games))
        else:
            st.html(PAGE_CSS + page_finished(season, games))
    elif page == "Standings":
        st.html(PAGE_CSS + page_standings(season, games))
    else:
        all_teams = [t for ts in season["divisions"].values() for t in ts]
        team = st.selectbox("Team", all_teams, index=None, placeholder="Pick a team to see its matches…",
                            label_visibility="collapsed", key="team")
        st.html(PAGE_CSS + (page_team(season, games, team) if team else page_teams(season, games)))

    st.html(f'<div class="updated" style="color:#8b8ba3;font-size:.78rem">'
            f'All times Eastern · {season["now"]:%b} {season["now"].day}, ' + f'{season["now"]:%I:%M %p}'.lstrip("0") + '</div>')


main()
