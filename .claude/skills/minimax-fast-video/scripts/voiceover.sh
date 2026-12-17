#!/usr/bin/env bash
# Guaranteed Arabic narration: Piper TTS (CPU, offline after download) + ffmpeg mux. Replaces the model's own speech.
# usage: voiceover.sh "<diacritized Arabic text>" in.mp4 out.mp4 [delay_ms]
# Voice: ar_JO-kareem-medium (MSA male; pronounces qaf correctly, NOT Egyptian accent). Lip-sync will NOT match the model's mouth.
set -e; T="$1"; IN="$2"; OUT="$3"; D="${4:-300}"; W=${PIPER_DIR:-/tmp/piper}; mkdir -p "$W"; cd "$W"
pip install -q piper-tts >/dev/null 2>&1 || true
for f in ar_JO-kareem-medium.onnx ar_JO-kareem-medium.onnx.json; do
  [ -f $f ] || curl -sSL -o $f "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/$f"; done
echo "$T" | python3 -m piper -m ar_JO-kareem-medium.onnx -f vo.wav
cd - >/dev/null
ffmpeg -v error -y -i "$IN" -i "$W/vo.wav" -filter_complex "[1:a]adelay=${D}|${D},loudnorm=I=-16:TP=-1.5,apad[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 160k -shortest "$OUT"
