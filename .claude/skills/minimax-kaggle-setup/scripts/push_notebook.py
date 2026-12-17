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
cfg = json.load(open(a.shots))
# local image files -> embedded (shot keys start_file / end_file / ref_files, paths relative to the shots file)
import base64, io, hashlib
from PIL import Image
cfg.setdefault("images", {}); base = os.path.dirname(os.path.abspath(a.shots))
def _embed(path, tag):
    im = Image.open(os.path.join(base, path)).convert("RGB"); im.thumbnail((1024, 1024))   # Kaggle: notebook source < 1 MB
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88); b = base64.b64encode(buf.getvalue()).decode()
    name = "img_" + hashlib.md5(b.encode()).hexdigest()[:8] + ".jpg"   # identical images are embedded once
    cfg["images"][name] = b
    return "/kaggle/working/imgs/" + name
exp = []
for sh in cfg["shots"]:   # "variants": N -> N takes with different seeds (use for spoken dialogue, see minimax-fast-video)
    n = int(sh.pop("variants", 1))
    for k in range(n):
        c = dict(sh); 
        if n > 1: c["name"] = f"{sh['name']}_take{k+1}"; c["seed"] = int(sh.get("seed", 2026)) + k * 37
        exp.append(c)
cfg["shots"] = exp
for i, sh in enumerate(cfg["shots"]):
    if sh.get("start_file"): sh["start"] = _embed(sh.pop("start_file"), f"s{i}_start")
    if sh.get("end_file"): sh["end"] = _embed(sh.pop("end_file"), f"s{i}_end")
    if sh.get("voice_file"):   # voice reference wav (>= 2 s, needs >= 1 reference image): timbre/accent of the spoken line
        vf = os.path.join(base, sh.pop("voice_file"))   # compress to mp3 (size limit); the notebook re-encodes it with ffmpeg anyway
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", vf, "-ac", "1", "-b:a", "64k", "-f", "mp3", "-"], capture_output=True, check=True).stdout
        b = base64.b64encode(raw).decode(); nm = "voice_" + hashlib.md5(b.encode()).hexdigest()[:8] + ".mp3"
        cfg["images"][nm] = b; sh["voice"] = "/kaggle/working/imgs/" + nm
    if sh.get("ref_files"): sh["refs"] = [_embed(f, f"s{i}_ref{j}") for j, f in enumerate(sh.pop("ref_files"))]
shots = json.dumps(cfg, ensure_ascii=False)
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
