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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
:root{ --panel:#18163a; --panel2:#221f4d; --line:rgba(160,150,255,.18); --ink:#f4f3ff;
       --muted:rgba(214,210,255,.68); --accent:#ff7a2f; --accent2:#ff2e88; --win:#2bf5a0; --live:#ff3b6b;
       --west:#22d3ee; --east:#c26bff; --gold:#ffd23f; }
.stApp{ background:radial-gradient(1200px 600px at 10% -10%,rgba(255,46,136,.22),transparent 60%),
                   radial-gradient(1000px 600px at 100% 0%,rgba(34,211,238,.18),transparent 55%),
                   linear-gradient(180deg,#0f0c29 0%,#141038 50%,#0b0a22 100%) fixed; }
[data-testid="stHeader"]{ background:transparent; }
[data-testid="stSegmentedControl"] button[aria-checked="true"], [data-testid="stSegmentedControl"] button[kind*="Active"]{
  background:linear-gradient(135deg,var(--accent),var(--accent2)) !important; color:#fff !important; border-color:transparent !important; }
html, body, [class*="st-"], .stMarkdown, p, span, div{ font-family:'Inter',-apple-system,"Segoe UI",Roboto,sans-serif; }
.block-container{ padding-top:1.6rem; max-width:1180px; }
.hero{ display:flex; align-items:center; gap:.9rem; margin-bottom:1rem; }
.hero-mark{ width:54px; height:54px; border-radius:14px; display:flex; align-items:center; justify-content:center;
            font-size:28px; background:linear-gradient(135deg,var(--gold),var(--accent) 45%,var(--accent2)); box-shadow:0 8px 26px rgba(255,46,136,.45); }
.hero-title{ font-size:2.3rem; font-weight:900; letter-spacing:-1px; line-height:1.1; margin:0;
             background:linear-gradient(90deg,var(--gold),var(--accent) 40%,var(--accent2) 75%,var(--east));
             -webkit-background-clip:text; background-clip:text; color:transparent; }
.hero-sub{ font-size:1rem; color:var(--muted); margin:.35rem 0 0; }
</style>
"""

PAGE_CSS = """
<style>
.sec{ font-size:.8rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; color:var(--accent);
      margin:1.3rem 0 .6rem; padding-left:.6rem; border-left:4px solid var(--accent2); display:flex; gap:.6rem; align-items:baseline; flex-wrap:wrap; }
.sec small{ color:var(--muted); font-weight:600; letter-spacing:.02em; text-transform:none; font-size:.8rem; }
.grid2{ display:grid; grid-template-columns:repeat(auto-fit,minmax(440px,1fr)); gap:18px; }
.grid3{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); gap:14px; }
.card{ background:linear-gradient(160deg,var(--panel2),var(--panel)); border:1px solid var(--line); border-radius:12px; overflow:hidden;
       border-top:3px solid var(--dc,var(--accent)); box-shadow:0 6px 20px rgba(0,0,0,.25); transition:transform .15s, box-shadow .15s; }
.card:hover{ transform:translateY(-2px); box-shadow:0 10px 28px color-mix(in srgb,var(--dc,var(--accent)) 30%,transparent); }
.card.d-West{ --dc:var(--west); } .card.d-East{ --dc:var(--east); }
.card.live{ border-color:var(--live); box-shadow:0 0 0 1px var(--live),0 0 22px rgba(255,59,107,.45); }
.dv{ font-weight:800; color:var(--dc,var(--ink)); }
.card-head{ padding:.6rem .9rem; font-weight:700; color:var(--muted); background:color-mix(in srgb,var(--dc,var(--accent)) 14%,transparent); font-size:.8rem;
            border-bottom:1px solid var(--line); display:flex; justify-content:space-between; align-items:center; gap:.5rem; }
.card-head b{ color:var(--dc,var(--ink)); font-size:.95rem; }
.badge{ font-size:.7rem; font-weight:800; letter-spacing:.06em; text-transform:uppercase; padding:.15rem .5rem;
        border-radius:999px; background:color-mix(in srgb,var(--dc,var(--accent)) 22%,transparent); color:var(--ink); white-space:nowrap; }
.badge.final{ background:rgba(255,210,63,.18); color:var(--gold); }
.badge.live{ background:linear-gradient(90deg,var(--live),var(--accent2)); color:#fff; animation:pulse 1.6s infinite; }
@keyframes pulse{ 0%,100%{ box-shadow:0 0 0 0 rgba(255,59,107,.6); } 50%{ box-shadow:0 0 0 6px rgba(255,59,107,0); } }
.badge.live::before{ content:"● "; }
table.st{ width:100%; border-collapse:collapse; font-size:.9rem; color:var(--ink); }
table.st th{ font-size:.72rem; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:.05em;
             padding:.5rem .45rem; text-align:right; border-bottom:1px solid var(--line); }
table.st td{ padding:.5rem .45rem; text-align:right; font-variant-numeric:tabular-nums; border-bottom:1px solid var(--line); }
table.st tr:last-child td{ border-bottom:none; }
table.st th.team, table.st td.team{ text-align:left; }
table.st td.pos{ color:var(--muted); width:1.6rem; text-align:center; }
table.st th.pos{ text-align:center; }
table.st td.pct{ font-weight:800; }
.pos-d{ color:var(--win); } .neg-d{ color:#ff5c7a; }
table.st tbody tr:nth-child(-n+2) td.pos{ color:var(--gold); font-weight:800; }
table.st tbody tr:hover td{ background:color-mix(in srgb,var(--dc,var(--accent)) 10%,transparent); }
.row{ display:flex; justify-content:space-between; align-items:center; padding:.45rem .9rem; color:var(--muted); font-size:.92rem; }
.row .at{ font-size:.72rem; font-weight:700; margin-right:.35rem; }
.row .score{ font-weight:800; font-variant-numeric:tabular-nums; min-width:1.8rem; text-align:right; color:var(--ink); }
.row.won{ color:var(--ink); font-weight:700; background:linear-gradient(90deg,rgba(43,245,160,.18),transparent 75%); }
.row.won .score{ color:var(--win); }
.row.ink{ color:var(--ink); }
.plays{ border-top:1px solid var(--line); padding:.4rem .9rem .6rem; font-size:.8rem; color:var(--muted); }
.plays summary{ cursor:pointer; font-weight:700; padding:.15rem 0; }
.play{ display:flex; gap:.6rem; padding:.18rem 0; }
.play .when{ min-width:4.6rem; font-variant-numeric:tabular-nums; }
.play .what{ flex:1; color:var(--ink); }
.play .sc{ font-variant-numeric:tabular-nums; font-weight:700; }
.empty{ color:var(--muted); padding:1.2rem 0; }
.byes{ font-size:.82rem; color:var(--muted); margin:.5rem 0 0; }
.byebox{ background:linear-gradient(90deg,rgba(255,46,136,.12),rgba(34,211,238,.10)); border:1px dashed var(--accent2); border-radius:12px; padding:.9rem; color:var(--muted); }
.record{ font-size:1.05rem; color:var(--muted); margin:.2rem 0 .4rem; }
.record b{ color:var(--ink); }
.trow{ display:grid; grid-template-columns:7.5rem 6.5rem 1fr 7rem; gap:.6rem; align-items:center;
       padding:.55rem .9rem; border-bottom:1px solid var(--line); font-size:.9rem; color:var(--ink); }
.trow:last-child{ border-bottom:none; }
.trow .mw{ color:var(--accent); font-size:.8rem; font-weight:700; }
.trow .res{ text-align:right; font-weight:800; font-variant-numeric:tabular-nums; }
.res.W{ color:var(--win); } .res.L{ color:#ff5c7a; } .res.T{ color:var(--ink); } .res.live{ color:var(--live); }
.trow.bye{ color:var(--muted); font-style:italic; }
.updated{ margin-top:1.4rem; font-size:.8rem; color:var(--muted); }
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

def _row(name, score, won, ink, at=False):
    cls = "won" if won else "ink" if ink else ""
    lead = '<span class="at">@</span>' if at else ""
    shown = "" if score is None else score
    return f'<div class="row {cls}"><span>{lead}{_e(name)}</span><span class="score">{shown}</span></div>'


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
    body = (_row(g["away"], s["as"], a_won, ink) + _row(g["home"], s["hs"], h_won, ink, at=True)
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
            body += (f'<tr><td class="pos">{i}</td><td class="team">{_e(r["team"])}</td>'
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
    out = (f'<div class="sec">{_e(team)}<small>{_e(division)} Division</small></div>'
           f'<div class="record"><b>{rec}</b> · {place}{"st" if place == 1 else "nd" if place == 2 else "rd" if place == 3 else "th"} '
           f'in the {_e(division)} · {row["pf"]} scored, {row["pa"]} allowed</div><div class="card d-{_e(division)}">')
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
                f'<span>{"vs" if home else "at"} {_e(opp)}</span>{res}</div>')
    return out + "</div>"


def page_teams(season, games):
    cards = ""
    for division, teams in season["divisions"].items():
        rows = {r["team"]: r for r in standings(season, games, division)}
        body = "".join(
            f'<div class="trow" style="grid-template-columns:1fr auto"><span>{_e(t)}</span>'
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
        f'<p class="hero-title">{_e(season["name"])}</p>'
        f'<p class="hero-sub">2026–27 regular season{" · " + str(n_live) + " live now" if n_live else ""}</p></div></div>',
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

    st.html(f'<div class="updated" style="color:rgba(214,210,255,.68);font-size:.8rem">'
            f'All times Eastern · {season["now"]:%b} {season["now"].day}, ' + f'{season["now"]:%I:%M %p}'.lstrip("0") + '</div>')


main()
