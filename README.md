# Shift Dashboard

Numbers-only shift dashboard: replens, puts, moves, stock picks, RHTK date,
CFD date, staffing, pick goal, and free astrays, with history by date.

- `index.html` — static page; reads `data.json`, with an embedded fallback
  snapshot so it also works offline.
- `data.json` — allowlisted numeric/date fields only.
- `sync.py` — regenerates `data.json` and the embedded fallback from a saved
  board-state JSON file: `python3 sync.py board-state.json`

Publishing: push these files to the `shift-dashboard` repository, then enable
Pages from the `main` branch root. Re-run sync and push after each update.
