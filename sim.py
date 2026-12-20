"""
Game simulator. A game with no hand-entered score is played out from its
kickoff time: the whole game is decided up front from a seed (the game id),
then revealed as real time passes. Nothing is stored -- the same game always
plays out the same way.

Clock: the game clock runs at RATE real seconds per game second, with TV
commercial breaks where the clock stops: after every score, once in the middle
of each quarter, between the 1st/2nd and 3rd/4th quarters, and at the
two-minute warning of each half. Halftime is 13 real minutes. A game lasts
about 3 hours. A tie after four quarters stands (no overtime).
"""

import hashlib
import random
from datetime import datetime

GAME_SEC = 60 * 60        # game-clock seconds
RATE = 2.2                # real seconds per game-clock second while the clock runs
HALF_REAL = 13 * 60       # halftime
BREAK_SCORE = 2 * 60      # commercial after a score
BREAK_TV = 150            # mid-quarter TV timeout, quarter change, two-minute warning


def _rng(game_id):
    return random.Random(int(hashlib.sha256(game_id.encode()).hexdigest()[:16], 16))


def ratings(season):
    """Net points per game from the hand-entered results only (fixed, so sims never shift)."""
    tot, gp = {}, {}
    for wk in season["weeks"]:
        for g in wk["games"]:
            if g.get("hs") is None or g.get("as") is None:
                continue
            for t, d in ((g["home"], g["hs"] - g["as"]), (g["away"], g["as"] - g["hs"])):
                tot[t] = tot.get(t, 0) + d
                gp[t] = gp.get(t, 0) + 1
    return {t: max(-25, min(25, tot[t] / gp[t])) for t in tot}


def _probs(edge):
    """Chance a drive ends in a TD / a field goal, for a team with this edge (points)."""
    td = min(0.45, max(0.10, 0.28 + 0.0045 * edge))
    fg = min(0.24, max(0.10, 0.17 + 0.0015 * edge))
    return td, fg


def play(game, rate):
    """Every scoring play of the game: list of (game_second, team, points, text)."""
    return _run(game, rate)[0]


def _run(game, rate):
    """(scoring events, drives). A drive is (start_sec, end_sec, team, result, fg_yards);
    result is td / fg / safety / punt / half (clock ran out)."""
    rng = _rng(game["id"])
    home, away = game["home"], game["away"]
    edge = rate.get(home, 0) - rate.get(away, 0) + 2.5          # home field
    p = {home: _probs(edge / 2), away: _probs(-edge / 2)}
    first = rng.choice([home, away])
    other = {home: away, away: home}
    events, drives = [], []
    for half in (0, 1):
        clock = half * GAME_SEC // 2
        end = clock + GAME_SEC // 2
        team = first if half == 0 else other[first]
        while clock < end:
            start = clock
            clock += rng.randint(90, 300)
            if clock >= end:
                drives.append((start, end, team, "half", 0))
                break
            n_ev = len(events)
            td, fg = p[team]
            r = rng.random()
            if r < td:
                if rng.random() < 0.06:
                    ok = rng.random() < 0.48
                    events.append((clock, team, 8 if ok else 6,
                                   "Touchdown, two-point try " + ("good" if ok else "no good")))
                else:
                    ok = rng.random() < 0.95
                    events.append((clock, team, 7 if ok else 6,
                                   "Touchdown, kick " + ("good" if ok else "missed")))
            elif r < td + fg:
                yards = rng.randint(22, 54)
                events.append((clock, team, 3, f"{yards}-yard field goal"))
            elif r < td + fg + 0.012:
                events.append((clock, other[team], 2, "Safety"))
            if len(events) == n_ev:
                drives.append((start, clock, team, "punt", 0))
            else:
                text = events[-1][3]
                res = "td" if text.startswith("Touchdown") else "safety" if text == "Safety" else "fg"
                drives.append((start, clock, team, res, int(text.split("-")[0]) if res == "fg" else 0))
            team = other[team]
    return events, drives


# ---------------------------------------------------------------- down & distance
# Positions are yards from the offense's own goal line (0-100).

def abbr(name):
    return name.split()[0][:3].upper()


def _snaps(rng, result, fg_yards):
    """Every snap of one drive as (down, to_go, pos, goal_to_go), matching the drive's result."""
    start = 25 if rng.random() < 0.5 else rng.randint(15, 40)
    if result == "safety":
        start = rng.randint(2, 9)
        out = [(1, 10, start, False)]
        if rng.random() < 0.5:
            loss = rng.randint(1, start - 1) if start > 1 else 0
            out.append((2, 10 + loss, start - loss, False))
        return out
    if result == "td":
        target = 100
    elif result == "fg":
        target = max(1, min(99, 100 - (fg_yards - 17)))
    else:                                   # punt, or the clock ran out
        target = rng.randint(start, min(70, start + 45))
    target = max(target, start)
    out, pos = [], start
    while True:
        goal = pos + 10 >= 100
        togo = 100 - pos if goal else 10
        marker = pos + togo
        left = target - pos
        stall = result != "td" and left < togo
        if stall:
            k, total = 3, left
        elif goal:                          # goal to go on a touchdown drive: punch it in
            k, total = rng.choice([1, 2, 2, 3]), left
        else:
            k = rng.choice([1, 2, 2, 3, 3])
            total = max(togo, min(left, togo + rng.randint(0, 14)))
        cum, gains = 0, []
        for _ in range(k - 1):
            g = rng.randint(-2, 6)
            g = min(g, togo - 1 - cum, total - cum if stall else togo - 1 - cum)
            g = max(g, 1 - (pos + cum))     # never behind our own goal line
            gains.append(g)
            cum += g
        gains.append(total - cum)
        down = 1
        for g in gains:
            out.append((down, marker - pos, pos, goal))
            pos += g
            down += 1
        if stall:
            out.append((4, marker - pos, pos, goal))
            return out
        if pos >= 100:
            return out


def _spot(pos, team, opp):
    if pos == 50:
        return "50"
    return f"{abbr(team)} {pos}" if pos < 50 else f"{abbr(opp)} {100 - pos}"


def _nth(n):
    return {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}[n]


def situation(game, rate, gsec):
    """Who has the ball and where, at game second gsec: {"team", "text"} or None."""
    if gsec >= GAME_SEC:
        return None
    other = {game["home"]: game["away"], game["away"]: game["home"]}
    drives = _run(game, rate)[1]
    for i, (start, end, team, result, fg_yards) in enumerate(drives):
        if not start <= gsec < end:
            continue
        snaps = _snaps(random.Random(f"{game['id']}-drive{i}"), result, fg_yards)
        span = max(1, end - start - 15)
        shown = [sn for j, sn in enumerate(snaps) if start + 15 + j * span / len(snaps) <= gsec]
        if not shown:
            punt = i > 0 and drives[i - 1][3] == "punt" and drives[i - 1][1] == start
            return {"team": team, "text": f"{abbr(team)} " + ("fielding the punt" if punt else "receiving the kickoff")}
        down, togo, pos, goal = shown[-1]
        dist = "Goal" if goal else str(togo)
        return {"team": team, "text": f"{abbr(team)} · {_nth(down)} & {dist} at {_spot(pos, team, other[team])}"}
    return None


def breaks(events):
    """Sorted (game_second, real_seconds, label) stoppages: commercials and halftime."""
    out = {}
    def add(g, dur, label):
        if 0 < g < GAME_SEC and g not in out:
            out[g] = (dur, label)
    add(GAME_SEC // 2, HALF_REAL, "Halftime")                 # wins over a score at the gun
    for q in range(4):
        add(900 * q + 450, BREAK_TV, "Commercial")      # mid-quarter TV timeout
    add(900, BREAK_TV, "End of Q1 · Commercial")
    add(2700, BREAK_TV, "End of Q3 · Commercial")
    add(1800 - 120, BREAK_TV, "Two-minute warning")
    add(3600 - 120, BREAK_TV, "Two-minute warning")
    for g, _, _, _ in events:
        add(g, BREAK_SCORE, "Commercial")
    return sorted((g, d, l) for g, (d, l) in out.items())


def game_length(events):
    return GAME_SEC * RATE + sum(d for _, d, _ in breaks(events))


def _label(gsec):
    q = min(4, gsec // 900 + 1)
    left = 900 * q - gsec
    return f"Q{q} · {left // 60}:{left % 60:02d}"


def game_clock(kickoff, now, events):
    """(status, game_second, label). status: upcoming / live / final."""
    real = (now - kickoff).total_seconds()
    if real < 0:
        return "upcoming", 0, ""
    cur = 0
    for g, dur, label in breaks(events) + [(GAME_SEC, 0, "")]:
        run = (g - cur) * RATE
        if real < run:
            gsec = cur + int(real / RATE)
            return "live", gsec, _label(gsec)
        real -= run
        cur = g
        if real < dur:
            if label == "Halftime" or label.startswith("End of"):
                return "live", g, "📺 " + label if label != "Halftime" else label
            return "live", g, f"📺 {label} · {_label(g).replace(' · ', ' ')}"
        real -= dur
    return "final", GAME_SEC, "Final"


def quarter_of(gsec):
    return min(4, (gsec - 1) // 900 + 1)


def state(game, rate, now):
    """Current view of a game: status, scores, clock label, scoring plays so far."""
    if game.get("hs") is not None and game.get("as") is not None:
        return {"status": "final", "hs": game["hs"], "as": game["as"], "label": "Final", "plays": None}
    events = play(game, rate)
    status, gsec, label = game_clock(game["kickoff_dt"], now, events)
    if status == "upcoming":
        return {"status": status, "hs": None, "as": None, "label": "", "plays": []}
    plays = [e for e in events if e[0] <= gsec]
    hs = sum(pts for _, t, pts, _ in plays if t == game["home"])
    as_ = sum(pts for _, t, pts, _ in plays if t == game["away"])
    out = []
    h = a = 0
    for sec, t, pts, text in plays:
        if t == game["home"]:
            h += pts
        else:
            a += pts
        left = 900 * quarter_of(sec) - sec
        out.append({"q": quarter_of(sec), "clock": f"{left // 60}:{left % 60:02d}",
                    "team": t, "text": text, "as": a, "hs": h})
    sit = situation(game, rate, gsec) if status == "live" else None
    return {"status": status, "hs": hs, "as": as_, "label": label, "plays": out, "sit": sit}
