---
name: minimax-kaggle-setup
description: Set up MiniMax H3 Turbo (INT8, text/image/reference-to-video with audio) on a user's Kaggle account via the Kaggle REST API and run it on the free 2xT4 GPUs, with ntfy-based live monitoring and a live dashboard. Use when the user says "setup kaggle", "install minimax on my Kaggle", or wants MiniMax/Wan2GP video generation on Kaggle. For writing shots/prompts/settings after setup, use minimax-fast-video.
---

# MiniMax H3 on Kaggle: setup (proven end to end)

Result of this setup: a private Kaggle notebook `<owner>/<slug>` that, per run, downloads ~37 GB of weights (3.3 min), loads the model (3.7 min), then generates every shot in `shots.json` and writes mp4s (with 32 kHz stereo audio) to `/kaggle/working/outputs`. Progress goes to a private ntfy topic. Measured on 2xT4: 360p/3 s = 53 s, 480p/5 s = 164 s, 720p/5 s = 530 s.

## What the push script supports (v2, Dec 2026)
`push_notebook.py` shots.json keys beyond the basics: `variants` (N takes with different seeds), `language` (per shot, e.g. Arabic), `aspect` ("Auto (match image)" for portrait images), `start_file` / `end_file` / `ref_files` / `voice_file` (LOCAL files are embedded in the notebook; images are resized to 1024 and de-duplicated, voices compressed to mp3, because Kaggle limits notebook source to 1 MB), `max_minutes` (runtime cap). The template has a kill switch (`scripts/stop_run.sh`) and ntfy heartbeats; `scripts/log_usage.py` feeds the dashboard's weekly-usage card. Known limits: kill switch and fresh-account flow not yet tested end to end on Kaggle.

## Rules learned the hard way (follow them)
1. **Kaggle 429 (TooManyRequests)**: Kaggle sends no Retry-After. If ANY Kaggle call returns 429: **stop, tell the user, come back after 2 hours.** Never retry quickly, never poll Kaggle for progress.
2. **Monitor with ntfy only.** The notebook posts a heartbeat every 20 s; read it with `scripts/monitor.sh`. Zero Kaggle requests.
3. **Space Kaggle requests >= 20 s apart** and do them one at a time (sequentially). Output listing = 6+ pages, one request per page.
4. **Kaggle has no stop API**, and pushing a new version does NOT cancel a running one (a new push waits while one runs). The bundled notebook has a **kill switch**: `bash scripts/stop_run.sh` posts STOP to the private ntfy control topic `<topic>-ctl`; the notebook polls it every 15 s and exits (event STOPPED_BY_USER), and it also self-stops after `max_minutes` (shots.json key, default 90, event MAX_RUNTIME_STOP). It only works for runs pushed with this template version (older runs: the user presses Stop in Kaggle > Your Work > Active Events). Never start an experiment run before the previous one is finished or stopped.
5. **Never symlink the weights from an attached dataset.** `/kaggle/input` reads are lazy/slow: "Splitting DiT" hit ETA 14 h. The bundled notebook already COPIES them to `/kaggle/tmp` (3.65 min for 39 GB), which is the same speed as downloading from HuggingFace. **So the weights dataset gives no speed-up; skip it by default** (only useful if HuggingFace is unreachable).
6. Do not run Kaggle/curl polling loops in the background: agent-session background processes can die when the session idles; keep working in foreground (sleep <= 110 s per call) while a run is active.
7. **STANDING RULE (user): the moment a run reaches ALL_DONE, download the videos immediately** (`scripts/fetch_outputs.py`, then ffprobe + send them to the user), without asking or waiting; then run `scripts/log_usage.py`. Never leave finished videos on Kaggle.
8. Only stop processes you started. Never print tokens. The ntfy topic is the only secret of the monitor: keep it out of public repos (the dashboard takes it from the URL `#hash`).

## Steps (request each item from the user one at a time, only when needed)
0. **Ask the user for:** their Kaggle username (plain question), and the Kaggle API credential through the `request_credential` tool for host `www.kaggle.com` (bearer token; the proxy injects it into curl, you never see it). No HuggingFace token is needed (all weight repos are public); do not ask for one. If the user declines a credential request, do not ask again.
1. **Auth check** with one cheap call, e.g. `curl -s "https://www.kaggle.com/api/v1/kernels/list?user=<owner>&pageSize=1"`. 401/403 = credential missing; wait ~1 min after saving it and retry once.
2. **Write `shots.json`** (see skill `minimax-fast-video`; copy its `assets/shots.example.json`).
3. **Push + start**: `python3 scripts/push_notebook.py --owner <user> --slug minimax-h3 --shots shots.json`. It builds the notebook from `assets/minimax_notebook_template.ipynb`, injects shots + a random ntfy topic (saved to `./.minimax_topic`), sets GPU + internet + `machineShape: NvidiaTeslaT4` (this shape gives 2xT4, REQUIRED) and pushes. The push starts the run. Expect `"error":""`.
4. **Monitor**: `bash scripts/monitor.sh 10m` every ~100 s. Events: START, weights_ready (~3.7 min), engine_start, model_loaded, shot_start, shot_done, ALL_DONE; failures: LOAD_FAILED, ENGINE_DIED, ENGINE_EXIT, IMAGE_FAILED. Heartbeat fields: phase, pct, eta_s, text, gpu [[util,memMB,total,temp]x2], ram_gb.
   - weights_ready should be ~3.7 min. If "Splitting DiT" is stuck at 0/50 for > 3 min, the run is bad: ask the user to stop it (rule 4).
5. **Fetch videos** when ALL_DONE: `python3 scripts/fetch_outputs.py --owner <user> --slug minimax-h3 --out videos` (about 2 min; the mp4s sit on the last listing page). Verify with ffprobe; make a contact sheet: `ffmpeg -i v.mp4 -vf "fps=2,scale=427:-1,tile=4x3" -frames:v 1 sheet.jpg`, look at it, and report honestly.
6. **Live dashboard (optional)**: `assets/dashboard.html` is a standalone page that polls ntfy every 15 s from the viewer's browser (no agent involved). Host it as static page (e.g. GitHub Pages: user creates the repo, you push `index.html`, user enables Settings > Pages > main /root; the repo must be public on free plans). Open it as `https://<user>.github.io/<repo>/#<topic>`. Claude artifact pages CANNOT call ntfy (blocked), so do not use an artifact for live data.

**Weekly usage card:** after EVERY job run `python3 scripts/log_usage.py usage.json` (merges ntfy history into usage.json; ntfy keeps only ~12 h) and commit/push usage.json to the dashboard repo; the dashboard's card shows GPU hours vs the 30 h/week quota, runs, videos, minutes per video. Kaggle has no quota API, so it is an estimate from our own runs.

## Optional: private weights dataset (not recommended, see rule 5)
`scripts/download_weights.py` then `scripts/upload_weights_dataset.py <owner> <slug>` (chunked resumable blob upload, ~20 min for 37 GB, needs 40 GB disk; rerun resumes; stop on 429), then `push_notebook.py ... --dataset <owner>/<slug>`. The notebook matches dataset files by basename and copies them.

## Weights used (variant "fused", ~37 GB)
`MATLOWAI/minimax-h3-fused-turbo-int8-convrot` diffusion_models/minimax_h3_fused_refdelta_r1024_turbo8_mystic07_int8_convrot.safetensors (21 GB, supports Reference->Video + voice clone); `DeepBeepMeep/MiniMax-H3`: Qwen3-VL-32B-Instruct/qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf (14.6 GB), minimax_h3/minimax_h3_video_vae_int8_convrot.safetensors (2.8 GB), MiniMax-H3-audio_vae_fp32.safetensors (0.6 GB). Engine: Wan2GP pinned commit b8b18f8 (inside the notebook).

## Troubleshooting
- Notebook needs 2 GPUs; "This notebook needs 2 GPUs" = wrong machineShape.
- 720p/5 s uses ~14 of 15 GB per GPU: longer 720p clips will OOM (ENGINE_DIED). Use 540p for longer clips.
- Heartbeat `stale_s` large = the run is finished or the engine died; check events.
