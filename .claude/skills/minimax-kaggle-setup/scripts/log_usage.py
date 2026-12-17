#!/usr/bin/env python3
"""Merge Kaggle run history from ntfy into usage.json (read by the dashboard's weekly-usage card).
usage: log_usage.py usage.json [topic]   (topic default: ./.minimax_topic)
ntfy keeps only ~12 h of messages, so run this after EVERY job (and commit/push usage.json). Existing entries are kept;
a run is keyed by its START time. minutes = START -> last message (= session wall time, what Kaggle's GPU quota counts, approx).
usage.json holds no secrets (no topic). Kaggle exposes no quota API, so these are estimates from our own runs."""
import json, os, sys, time, urllib.request, datetime
path = sys.argv[1]; topic = sys.argv[2] if len(sys.argv) > 2 else open(".minimax_topic").read().strip()
raw = urllib.request.urlopen(f"https://ntfy.sh/{topic}/json?poll=1&since=12h", timeout=60).read().decode()
db = json.load(open(path)) if os.path.exists(path) else {"quota_hours": 30, "runs": []}
known = {r["start"]: r for r in db["runs"]}
runs, cur = [], None
for l in raw.splitlines():
    try: e = json.loads(l); m = json.loads(e["message"]) if e.get("event") == "message" else None
    except Exception: continue
    if not m: continue
    ts = e["time"]
    if m.get("event") == "START":
        if cur and ts - cur["s"] < 30: continue          # older template posted START twice
        cur = {"s": ts, "last": ts, "shots": set(), "end": None}; runs.append(cur)
    elif cur:
        cur["last"] = max(cur["last"], ts)
        if m.get("event") == "shot_done": cur["shots"].add(m.get("shot"))
        if m.get("event") in ("ALL_DONE", "STOPPED_BY_USER", "MAX_RUNTIME_STOP"): cur["end"] = m["event"]
now = time.time()
for r in runs:
    iso = datetime.datetime.fromtimestamp(r["s"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    status = {"ALL_DONE": "done", "STOPPED_BY_USER": "stopped", "MAX_RUNTIME_STOP": "capped"}.get(r["end"], "running" if now - r["last"] < 120 else "unknown")
    known[iso] = {"start": iso, "minutes": round((r["last"] - r["s"]) / 60, 1), "shots": len(r["shots"]), "status": status, "gpu": "2xT4"}
db["runs"] = sorted(known.values(), key=lambda x: x["start"])
db["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(db, open(path, "w"), ensure_ascii=False, indent=1); print(len(db["runs"]), "runs in", path)
