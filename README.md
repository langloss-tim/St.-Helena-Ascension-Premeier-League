# CONCACAF Confederation Cup

The knockout bracket for the CONCACAF Confederation Cup.

Live at **https://sthapl.streamlit.app**, deployed on Streamlit Cloud from this repo's `main` branch.

## Rounds

Round 1 → Round of 16 → Quarter-finals → Semi-finals → Final.

Round 1 winners go through to the Round of 16. Round 1 is shown on its own
column at the left of the bracket until the Round of 16 games are set.

## Publishing results

Everything on the site comes from `cup.json`. Each round has a `name`, a
`size` (how many games it has, so empty slots show as TBD) and a list of
`matches`:

```json
{"home": "SWA Sharks", "away": "Slingerz", "hs": 4, "as": 0}
```

`hs`/`as` set = final; leave them `null` for a game that hasn't been played.
A draw needs `"pens": [home, away]` or `"winner": "<club>"` so the bracket
knows who went through. Bump `"updated"` when you change the file.

## Files

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit site (the bracket) |
| `cup.json` | Every round and result |

Run locally: `pip install -r requirements.txt && streamlit run app.py`

## Deploying

Push to `main` with GitHub Desktop. Streamlit Cloud redeploys within a minute
or two. If a deploy still shows the old version, open the app and choose
**Manage app → ⋮ → Reboot app**.
