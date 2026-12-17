#!/usr/bin/env python3
"""Push the MiniMax H3 notebook to the user's Kaggle account (also starts a GPU run).
usage: push_notebook.py --owner USER --slug minimax-h3 --shots shots.json [--dataset USER/minimax-h3-weights] [--topic T]
Auth is injected by the agent proxy (credential saved for www.kaggle.com); no token is passed here."""
import argparse, json, os, secrets, subprocess, sys
ap = argparse.ArgumentParser()
ap.add_argument("--owner", required=True); ap.add_argument("--slug", default="minimax-h3")
ap.add_argument("--title", default=None); ap.add_argument("--shots", required=True)
ap.add_argument("--dataset", default=None, help="optional weights dataset owner/slug (see SKILL: usually NOT worth it)")
ap.add_argument("--topic", default=None, help="ntfy topic; default: random, saved to ./.minimax_topic")
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
nb = open(os.path.join(here, "..", "assets", "minimax_notebook_template.ipynb")).read()
topic = a.topic or (open(".minimax_topic").read().strip() if os.path.exists(".minimax_topic") else "mmx-" + secrets.token_hex(8))
open(".minimax_topic", "w").write(topic)
shots = json.dumps(json.load(open(a.shots)), ensure_ascii=False)
assert "'''" not in shots
# the notebook JSON stores source as JSON strings -> escape the injected JSON the same way
nbj = json.loads(nb)
for c in nbj["cells"]:
    c["source"] = [l.replace("__SHOTS_JSON__", shots).replace("__NTFY_TOPIC__", topic) for l in c["source"]]
body = {"slug": f"{a.owner}/{a.slug}", "newTitle": a.title or a.slug.replace("-", " "), "text": json.dumps(nbj),
        "language": "python", "kernelType": "notebook", "isPrivate": True, "enableGpu": True,
        "enableInternet": True, "machineShape": "NvidiaTeslaT4"}   # this shape gives 2x T4 (needed)
if a.dataset: body["datasetDataSources"] = [a.dataset]
out = subprocess.run(["curl", "-sS", "-m", "120", "-X", "POST", "https://www.kaggle.com/api/v1/kernels/push",
                      "-H", "Content-Type: application/json", "-d", "@-"], input=json.dumps(body), capture_output=True, text=True).stdout
print(out[:400]); print("ntfy topic:", topic, "(keep private; it is the only secret of the monitor)")
if '"error":""' not in out.replace(" ", ""): sys.exit("push failed - read the message above (429 => stop, wait 2 h)")
