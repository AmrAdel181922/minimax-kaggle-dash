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
`name, seed, resolution, duration, prompt, sound, music, dialogue, start, end, refs, ref_names, steps, sampler, shift`. Top-level keys act as defaults. See `assets/shots.example.json`. Push with `minimax-kaggle-setup/scripts/push_notebook.py`.
- `sound`: foley/ambience text (this produced footsteps, engines, wind). `music`: leave "" unless wanted.
- `dialogue`: the model can speak lines with lip-sync; the headless runner hard-codes language "English" (edit the `"English"` argument in the notebook for Arabic etc.; supported list: English, Chinese, Spanish, French, German, Japanese, Korean, Hindi, Urdu, Arabic, Portuguese, Russian, Italian, Turkish, Indonesian). Arabic/Egyptian quality is NOT verified: test on a 360p/3 s shot first. For precise narration, voice-over generated separately and merged with ffmpeg is the safer route.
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
