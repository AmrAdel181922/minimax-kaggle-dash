#!/usr/bin/env python3
"""Download the mp4s a finished notebook wrote to /kaggle/working/outputs.
The output listing also contains the cloned Wan2GP repo (~6 pages x 500 files), so the mp4s are on the LAST page.
One request per 20 s; stops on HTTP 429 (rule: then wait 2 hours, never retry quickly).
usage: fetch_outputs.py --owner USER --slug minimax-h3 --out ./videos"""
import argparse, json, os, subprocess, sys, time
ap = argparse.ArgumentParser(); ap.add_argument("--owner", required=True); ap.add_argument("--slug", default="minimax-h3"); ap.add_argument("--out", default="videos")
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
U = f"https://www.kaggle.com/api/v1/kernels/output?userName={a.owner}&kernelSlug={a.slug}"
tok, found = None, []
for page in range(1, 20):
    r = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", U + (f"&pageToken={tok}" if tok else "")], capture_output=True, text=True).stdout
    body, code = r.rsplit("\n", 1); print("page", page, code, flush=True)
    if code == "429": sys.exit("STOPPED_ON_429: wait 2 hours before any further Kaggle call")
    d = json.loads(body)
    found += [f for f in d.get("files", []) if f["fileName"].startswith("outputs/") and f["fileName"].endswith(".mp4")]
    tok = d.get("nextPageToken")
    if not tok: break
    time.sleep(20)
for f in found:
    p = os.path.join(a.out, os.path.basename(f["fileName"]))
    c = subprocess.run(["curl", "-sL", "-w", "%{http_code}", "-o", p, f["url"]], capture_output=True, text=True).stdout
    print(p, c, os.path.getsize(p))
