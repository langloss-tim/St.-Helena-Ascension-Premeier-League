# NFL Europe

Standings and results for NFL Europe.

Live at **https://sthapl.streamlit.app**, deployed on Streamlit Cloud from this repo's `main` branch.

## Divisions

- **West:** Edinburgh Scottish Claymores, London Monarchs, Barcelona Dragons,
  Thonon Black Panthers, Amsterdam Admirals, Amay Atomics
- **East:** Berlin Thunder, Frankfurt Galaxy, Graz Giants, Moscow Patriots,
  Rhein Fire, Hamburg Sea Devils

## Pages

- **Matches** — Live / Upcoming / Finished. Live games refresh every 10 seconds
  and show the scoring plays as they happen.
- **Standings** — both divisions (W-L-T; a tie counts as half a win, then point
  differential, then points scored). Final games only.
- **Teams** — pick a team to see all its games and bye weeks.

## Season

Double round-robin inside each division: every team plays the other five
twice (once home, once away), 10 games each. Matchweeks run Tuesday–Monday;
each team plays at most once a week. Two league-wide bye weeks (Dec 8–14 and
Feb 2–8). Regular season ends March 1, 2027.

## How games are played

Matchweeks 1–2 are hand-entered results (`"as"`/`"hs"` in `season.json`).
Every other game kicks off at its time (Eastern) and is simulated by `sim.py`:
the whole game is decided from the game's id, then revealed in real time
(clock stops for commercial breaks after scores, mid-quarter, quarter changes and the two-minute warning; halftime 13 min; about 3 h per game;
no overtime, ties stand). Live cards show down, distance and field position
(e.g. "EDI · 1st & 10 at BAR 25"), built per drive to match its result. Nothing is stored, so a game always plays out the
same way. Putting `"as"`/`"hs"` on any game overrides the simulation.

## Files

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit site |
| `sim.py` | Live game simulator |
| `season.json` | Divisions, matchweeks, kickoffs, hand-entered scores |

Run locally: `pip install -r requirements.txt && streamlit run app.py`

## Deploying

Push to `main` with GitHub Desktop. Streamlit Cloud redeploys within a minute
or two. If a deploy still shows the old version, open the app and choose
**Manage app → ⋮ → Reboot app**.
