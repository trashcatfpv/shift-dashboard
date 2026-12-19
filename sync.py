#!/usr/bin/env python3
"""Prepare sanitized data.json from a saved board-state JSON file.

Usage: python3 sync.py board-state.json
The input may be the raw action result ({"data": {...}}) or its data object.
Only allowlisted numeric/date fields are copied. This script does not publish;
after it runs, push index.html, data.json, README.md, and sync.py to the
shift-dashboard repository through the GitHub connector (push_files).
"""
import json, re, sys, datetime
from pathlib import Path
root=Path(__file__).resolve().parent
raw=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else json.load(sys.stdin)
src=raw.get("data",raw)
def num(x):
    if x is None:return None
    try:
        f=float(x);return int(f) if f==int(f) else f
    except Exception:return None
stock={x["date"]:x for x in src.get("stockPicks",[])}
staff={x["date"]:x.get("level") for x in src.get("staffing",[])}
pick={x["date"]:x.get("percent") for x in src.get("pickGoals",[])}
free={x["date"]:x.get("count") for x in src.get("freeAstra",[])}
# Current replens split/date lives in the first card context; parse numbers only.
ctx=""
for c in src.get("carryovers",[]):
    if c.get("label")=="Replens not done":ctx=c.get("context","")
m=re.search(r"(\d+) scheduled / (\d+) eme.*?([A-Z][a-z]{2} \d+)",ctx)
current={"scheduled":int(m.group(1)),"eme":int(m.group(2)),"workDate":m.group(3)} if m else {}
# Preserve previously synced split detail for older days.
old={}
try:old={d["date"]:d for d in json.loads((root/"data.json").read_text())["days"]}
except Exception:pass
debrief={x["date"]:x for x in src.get("debriefs",[])}
days=[]
for sd in src.get("statusDays",[]):
    e={x["label"]:x for x in sd.get("entries",[])}
    def en(name):return e.get(name,{})
    # RHTK/CFD start AND end per day: progression is within-day end-start
    # (Dec 4 2026: 27th->30th = +3, not +7 vs prior row). Status entries may
    # contain stale duplicates; the last matching entry is the current one.
    rhtk_start=rhtk_end=cfd_start=cfd_end=None
    for x in sd.get("entries",[]):
        lab=x.get("label","")
        if lab.startswith("RHTK on"):
            rhtk_start=x.get("startValue");rhtk_end=x.get("endValue") or (lab.split()[-1] if not rhtk_start else None)
        if lab.startswith("CFD on"):
            cfd_start=x.get("startValue");cfd_end=x.get("endValue") or (lab.split()[-1] if not cfd_start else None)
    # Debrief start/end dates are authoritative (status snapshot may be stale/null).
    db=debrief.get(sd["date"],{})
    if db.get("picksStart"):rhtk_start=db["picksStart"]
    if db.get("picksEnd"):rhtk_end=db["picksEnd"]
    if db.get("cfdStart"):cfd_start=db["cfdStart"]
    if db.get("cfdEnd"):cfd_end=db["cfdEnd"]
    rhtk=rhtk_end or rhtk_start
    cfd=cfd_end or cfd_start
    d=sd["date"]; prior=old.get(d,{}).get("replens",{})
    split=current if d==src.get("dailyDay") else prior
    days.append({"date":d,
      "replens":{"start":num(en("Replens not done").get("startValue")),"end":num(en("Replens not done").get("endValue")),"completed":en("Replens not done").get("completedValue"),"scheduled":split.get("scheduled"),"eme":split.get("eme"),"workDate":split.get("workDate")},
      "puts":{"start":num(en("Putaways waiting").get("startValue")),"end":num(en("Putaways waiting").get("endValue"))},
      "moves":{"start":num(en("Moves").get("startValue")),"end":num(en("Moves").get("endValue")),"completed":en("Moves").get("completedValue")},
      "stockPicks":{"start":stock.get(d,{}).get("count"),"rolled":stock.get(d,{}).get("endCount")},
      "rhtkDate":rhtk,"rhtkStart":rhtk_start,"rhtkEnd":rhtk_end,"cfdDate":cfd,"cfdStart":cfd_start,"cfdEnd":cfd_end,"staffing":staff.get(d),"pickGoalPercent":pick.get(d),
      "freeAstrays":free.get(d,0 if d==src.get("dailyDay") else old.get(d,{}).get("freeAstrays"))})
data={"title":"Shift Dashboard","lastSynced":datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).isoformat(timespec="seconds"),"freeAstraysTotal":src.get("freeAstrayTotal"),"days":days}
(root/"data.json").write_text(json.dumps(data,indent=2)+"\n")
html=(root/"index.html").read_text()
html=re.sub(r"/\*FALLBACK_START\*/.*?/\*FALLBACK_END\*/","/*FALLBACK_START*/const FALLBACK="+json.dumps(data)+";/*FALLBACK_END*/",html,flags=re.S)
(root/"index.html").write_text(html)
print("Wrote sanitized data.json and refreshed embedded fallback.")
print("Next: push index.html, data.json, README.md, sync.py to shift-dashboard via GitHub connector push_files.")
