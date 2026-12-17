#!/usr/bin/env python3
"""Verify spoken dialogue of generated mp4s: transcribe with faster-whisper and compare to the target text.
usage: check_dialogue.py "target text" video1.mp4 [video2.mp4 ...] [--lang ar] [--model small]
Prints transcript + similarity (0-1) per video, marks the best. Letters-only compare (diacritics/punctuation ignored).
pip install faster-whisper (CPU is fine, ~1 min per clip)."""
import sys, re, difflib, unicodedata
import subprocess
import numpy as np
from faster_whisper import WhisperModel
def load(path):  # ffmpeg -> 16 kHz mono float32 (avoids PyAV version issues)
    raw = subprocess.run(['ffmpeg','-v','error','-i',path,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)
args = sys.argv[1:]; lang = "ar"; model = "small"
for flag in ("--lang", "--model"):
    if flag in args:
        i = args.index(flag); v = args[i+1]; del args[i:i+2]
        lang, model = (v, model) if flag == "--lang" else (lang, v)
target, vids = args[0], args[1:]
def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.category(c).startswith(("M", "P")))   # drop diacritics + punctuation
    s = re.sub(r"[أإآ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s).strip()
m = WhisperModel(model, device="cpu", compute_type="int8"); best = None
for v in vids:
    segs, _ = m.transcribe(load(v), language=lang, vad_filter=False, beam_size=5)
    t = " ".join(s.text.strip() for s in segs)
    sim = difflib.SequenceMatcher(None, norm(target), norm(t)).ratio()
    print(f"{v}\n  heard : {t}\n  score : {sim:.2f}")
    if best is None or sim > best[0]: best = (sim, v)
print(f"BEST: {best[1]} ({best[0]:.2f})  -> accept if >= 0.85, else regenerate with other seeds")
