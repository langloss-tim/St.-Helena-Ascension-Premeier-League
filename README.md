# NFL Europe

Standings and results for NFL Europe.

Live at **https://sthapl.streamlit.app**, deployed on Streamlit Cloud from this repo's `main` branch.

## Divisions

- **West:** Edinburgh Scottish Claymores, London Monarchs, Barcelona Dragons,
  Thonon Black Panthers, Amsterdam Admirals, Amay Atomics
- **East:** Berlin Thunder, Frankfurt Galaxy, Graz Giants, Moscow Patriots,
  Rhein Fire, Hamburg Sea Devils

## Publishing results

Everything on the site comes from `season.json`. Each matchweek has one game
day per division, with a date and its games:

```json
{"away": "Edinburgh Scottish Claymores", "home": "London Monarchs", "as": 10, "hs": 31}
```

`as`/`hs` set = final; leave them `null` for a game that hasn't been played.
Standings (W-L-T, a tie counts as half a win in Pct, then point differential,
then points for) are worked out from the final games. Bump `"updated"` when you
change the file.

## Files

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit site (standings + results by matchweek) |
| `season.json` | Divisions, matchweeks and every score |

Run locally: `pip install -r requirements.txt && streamlit run app.py`

## Deploying

Push to `main` with GitHub Desktop. Streamlit Cloud redeploys within a minute
or two. If a deploy still shows the old version, open the app and choose
**Manage app → ⋮ → Reboot app**.
