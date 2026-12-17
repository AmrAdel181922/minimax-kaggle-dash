---
name: minimax-fast-video
description: Fast video production settings and prompt/reference-image notes for MiniMax H3 Turbo on Kaggle 2xT4 (4-step distilled, audio included). Use in any project that needs AI video clips (shot lists, resolutions, durations, timings, reference images, dialogue/voice, audio, ffmpeg assembly). Requires the notebook from minimax-kaggle-setup.
---

# MiniMax H3 fast video (measured settings)

## Defaults that are fast and good
4 steps (`"⚡ Fast - 4 steps"`), sampler res_multistep, shift 12, 24 fps, 32 kHz stereo audio generated with the picture. Same seed + same prompt = byte-identical mp4 (verified by md5), so reruns are free to compare; change the seed to get a different take.

| resolution key | pixels | 3 s | 5 s (124 frames) | notes |
|---|---|---|---|---|
| `360p (fastest)` | 640x352 | 53 s | n/a | previews/blocking |
| `480p (recommended)` | 832x480 | | 164 s (31 s/step + 31 s VAE) | default |
| `540p` | 960x544 | | untested | use for longer clips |
| `720p (slow)` | 1280x704 | | 530 s (111 s/step, VAE+audio 77 s) | 14 of 15 GB VRAM: **max ~5 s**, longer will likely OOM |
Run overhead per notebook run: ~7.5 min (3.7 min weights + 3.7 min model load), paid once for ALL shots in the run: batch every shot into one `shots.json`.
Durations (frames): `3 s`=73, `4.5 s`=107, `5 s`=124, `6.5 s`=158, `8 s`=192, `10 s`=243, `12 s`=294, `15 s`=362. Aspects (notebook arg, default 16:9): 9:16, 1:1, 4:3, 3:4, 21:9, or match the first image.
Compare: Wan2.1-1.3B took ~73 min for 8 s on the same GPUs; MiniMax makes 8 s of 480p in ~4 min.

## shots.json (per shot keys)
`name, seed, resolution, duration, aspect ("Auto (match image)" for a portrait/odd start image), prompt, sound, music, dialogue, language, variants, start_file/end_file/ref_files (local images, embedded by push_notebook.py), start, end, refs, ref_names, steps, sampler, shift`. Top-level keys act as defaults. See `assets/shots.example.json`. Push with `minimax-kaggle-setup/scripts/push_notebook.py`.
- `sound`: foley/ambience text (this produced footsteps, engines, wind). `music`: leave "" unless wanted.
- `dialogue` + `language` (per shot, e.g. "Arabic"; default English): the model speaks the line with lip-sync. **Arabic is WORKABLE but imperfect** (tested Egyptian: sounded good, but "نخترق" came out as "نخترك" - the qaf was dropped). Mandatory routine for every spoken shot:
  1. Write the line with **tashkeel** on the tricky words (e.g. `إِحْنَا لازِم نَخْتَرِق دِفَاعَات`), keep it short (<= ~8 words per 5 s), one terminal mark, nothing after it. Put delivery/accent ("clear Egyptian Arabic, pronounce the letter qaf distinctly") in the visual prompt, NOT inside the language tag. Silent characters get no line.
  2. Generate **3 takes in one run** (shot key `"variants": 3` -> push_notebook.py expands it into 3 seeds; one run costs 1 model load, ~90 s per extra 360p take).
  3. Run `python3 scripts/check_dialogue.py "<plain target text>" take1.mp4 take2.mp4 take3.mp4` (faster-whisper, CPU). CAUTION: Whisper's language prior can "autocorrect" a dropped qaf, so the score is only a rough filter (it scored 0.97 on the take the user heard as wrong). **The user's ear is the final judge**: deliver the takes ranked and ask which pronounces correctly.
  4. If no take is right (TESTED: 3 takes with tashkeel all had the qaf wrong for the user): use `scripts/voiceover.sh "<tashkeel text>" in.mp4 out.mp4` = Piper ar_JO-kareem TTS (CPU, HF download works; edge-tts is blocked here) + ffmpeg mux. Pronounces qaf correctly, but it is MSA male (not Egyptian accent) and lip-sync does not match. Piper needs tashkeel in the text (`إِحْنَا لَازِم نَخْتَرِق ...`).
  Rules from the Arabic voiceover article (takalam.net, general TTS practice; it does NOT cover tashkeel or qaf): write the line the way it is SPOKEN, not as written Arabic (Egyptian wording); keep sentences short and split long ones; use real punctuation (full stop / question / exclamation) but not too many marks; spell numbers as Egyptian words ("خمسة وعشرين في المية"); respell foreign names in Arabic letters and test both forms; dialect of the line must match the intended voice; iterate on the TEXT, keep takes as drafts and compare. Whether tashkeel helps the model is untested: compare a diacritized take vs a plain take (the `variants` routine does this).
  Voice/sync findings (Dec 2026): Piper `ar_JO-kareem` = Jordanian/MSA male, NOT Egyptian (user: "خليجي"), and a replaced soundtrack is NOT lip-synced to the model's mouth (user: sync wrong). Proper fix = (a) Egyptian-dialect TTS, candidates found by search, none verified yet: VoiceTut-TTS (HF `mohammedaly22/VoiceTut-TTS`, Apache-2.0, 19 Egyptian voices, needs OmniVoice from GitHub + torch), EGTTS-V0.1 (XTTS-v2 fine-tune, Coqui license), NileTTS, kemetone; (b) a lip-sync pass (audio-driven, e.g. Wav2Lip/LatentSync on a Kaggle GPU) on the final audio, OR generate the shot with NO visible speaker mouth (back/side view or off-screen narrator) and mux the voice-over - then no sync is needed.
  USER VERDICT (Dec 2026): the model's NATIVE voice (no `voice_file`, start image + dialogue) sounded better/cleaner than voice-reference takes (Karim/Youssef samples: noisy, extra words). Do NOT use voice_file by default; keep native voice and just try more takes/spellings for the pronunciation.
  Web research (Comfy/Luma/other guides) found NO official Arabic-specific guidance; generic rules above come from the `<d>` tag guides (identity/action/delivery outside the tag, only language marker + words inside).
- Voice cloning needs >= 1 reference image and a voice file >= 2 s (each voice binds to a reference subject); the headless runner does not pass a voice file (passes None), so it needs a small notebook edit.

## Prompt recipe (worked: woman climbing a DC-3's boarding stairs)
One continuous action per clip, in this order: era/film look, subject (age, outfit, accessories), action, location, **named props with distinguishing features** (e.g. "Douglas DC-3, two wing-mounted radial engines, three-blade propellers, polished aluminum fuselage"), camera move (slow upward tracking from behind), light, background extras, "35mm film look". Result: consistent outfit/props across frames, no obvious warping. Limits seen: subject filmed from behind = no face, so no likeness; aircraft details are close to right but not guaranteed exact; each clip is 3-5 s with no story: plan scenes as several 5 s clips.

## Reference images (what we know)
- Reference->Video needs the **fused** variant (default in the template). Up to 3 images per shot in `refs` (paths inside the notebook, e.g. from an attached dataset `/kaggle/input/...`); `ref_names` gives names the prompt can use; the prompt builder refers to them as `<Subject 1>`... The headless run ignores refs on non-fused variants. Reference path was prepared but **not yet exercised in a finished run**: test with a 360p shot before a long batch.
- Start/end frame: `start` / `end` image paths give image->video / first+last-frame->video (works on all variants).
- To make reference/start images: FLUX.1-schnell is gated on HuggingFace (needs token, the user refused token requests); Z-Image in fp16 produced black images (use bf16/fp32); HF ZeroGPU anonymous quota ran out. A Kaggle notebook generating stills (separate run) worked, then upload them as a private dataset (`datasets/create/new`) and attach.
- Do not build a likeness of a real person from a name; describe a period-appropriate character instead (the Camelia clips show a dramatized actress, not the real person).

## Assemble
`ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4` for same-size clips; re-encode when sizes differ: `-vf scale=1280:704,fps=24 -c:v libx264 -crf 18 -c:a aac`. Add narration: `-i vo.wav -filter_complex "[0:a]volume=0.4[a0];[a0][1:a]amix=inputs=2:duration=first"`. Always view a contact sheet before reporting quality.
