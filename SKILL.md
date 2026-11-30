---
name: lecture-to-viral-shorts
description: Turn a long lecture / screen-share recording (any language incl. Hinglish) into viral-ready YouTube Shorts and Instagram Reels - find the best segment(s) on a topic from the transcript, cut 30 s or ~60 s portrait shorts in a split layout (shared screen top, presenter webcam bottom), add exactly-timed English (or Hinglish) word-highlighted reel captions on the split line, original royalty-free background music, whoosh/pop/flash effects, a transparent logo watermark, neon maths/explainer motion graphics replacing the screen panel, then give them viral file names plus YouTube titles, descriptions, tags, Instagram captions and hashtags. Use when the user asks to extract/make shorts, reels or clips from a long video, add captions/music/effects/watermark/motion graphics to shorts, or name/caption shorts to go viral.
---

# Lecture → viral Shorts / Reels

Everything runs locally with ffmpeg + Python (faster-whisper, Pillow, numpy). Scripts are in
`scripts/` next to this file; call them by absolute path. `examples/r2_scenes.py` is a complete,
proven motion-graphics example (Coefficient of Determination) to copy from.

## Ground rules
- **Never modify or delete the user's existing files.** Every output is a NEW file next to the source
  (or where the user says). Fixes to files *you* produced in this task may replace them.
- All temp work goes in the session scratchpad (or a `mktemp -d` dir). At the end delete temp files and
  any downloaded whisper model (`~/.cache/huggingface/hub/models--Systran--faster-whisper-*`) if the user
  asked to clean up; keep only finals. Use literal absolute paths or `"${VAR:?}"` in `rm -rf`.
- The shell may be **zsh**: unquoted `$var` does NOT word-split. Drive multi-arg ffmpeg calls from the
  Python scripts here (or bash arrays), not from space-joined shell strings.
- Many ffmpeg builds lack libass/drawtext - captions are therefore rendered as PNGs (captions.py).
- Run long steps (transcription of >5 min, motion-graphics renders) in the background and wait for the
  completion notice instead of polling.
- Music is synthesized (make_audio_assets.py) so it is original and free for YouTube/Instagram. Only
  download library music if the user explicitly asks, and then confirm licence + ask before downloading.

## Workflow

### 0. Setup
`PY=$(bash scripts/setup_env.sh | tail -1)` → venv python with faster-whisper, pillow, numpy.

### 1. Locate the topic
- `python3 scripts/probe.py info VIDEO` (duration, resolution).
- `python3 scripts/probe.py sheet VIDEO sheet.jpg --every 120` and view it: find where the topic is
  on screen (slides/notebook headings). Then a finer sheet around it (`--start --end --every 30`).
- `$PY scripts/transcribe.py VIDEO t.json --start S --dur D` over that window (≈10–15 min; run in the
  background, ~1× real time on CPU). Read the timestamped lines; pick the sentences that explain the
  concept. For a quick scan of a whole long lecture you may add `--model small`, but always re-transcribe
  the chosen window/short with the default model before writing captions.

#### Transcription models (do not change without reason)
- Default `large-v3-turbo` (int8, CPU): accurate for Hindi/Hinglish/English, fast enough. First run
  downloads ~1.6 GB. Fallbacks `medium,small` and auto-language are tried automatically per chunk.
- `transcribe.py` splits speech with VAD into independent ≤20 s chunks, quality-checks each one
  (coverage, word probability, logprob, repetition, stacked timestamps) and retries weak chunks, so a
  bad stretch can't wipe out the rest. Lines marked `??` and `OUT.review.txt` list chunks that still
  failed: listen to them (`probe.py frame` + the audio) and correct the text yourself; never guess.
- Never use a single `medium`/`small` pass with `--lang hi` for final captions: it silently stops after a
  few seconds or outputs garbage on code-mixed audio.

### 2. Choose clips (story first)
- 30 s short: one continuous, self-contained explanation.
- ~60 s "complete" short: 3–6 clips joined in **teaching order** even if out of lecture order:
  definition → each component → how they relate → formula/interpretation → takeaway.
  Start/end each clip on sentence boundaries (use segment start/end times, pad ~0.2 s).
- Check the screen at each clip midpoint (`probe.py frame`) so the top panel matches what is said.

### 3. Measure the layout
`probe.py frame VIDEO T f.png` and view it. Note `screen_crop` (shared screen without the webcam
tile) and `cam_crop` (box around the presenter's face; aspect ≈ 1080:(1920-top_h), e.g. 289×198 for
top_h 1180). Webcam tiles are usually bottom-right.

### 4. Cut the portrait short
Write a config and run `python3 scripts/cut_portrait.py cfg.json` (see docstring). It prints `joins`.
Save as e.g. `<Topic> Short (Portrait).mp4`. Extract a still at mid-point to verify the layout.

### 5. Transcribe the finished short (always)
`$PY scripts/transcribe.py SHORT.mp4 s.json` (default model; times are seconds in the short).
Check `s.review.txt` is empty; fix any `??` chunks by ear. For "complete" shorts, confirm every part
of the concept is actually spoken, in order, and fix clip choices if anything is missing.

### 6. Captions (default: ENGLISH, exactly timed)
Unless the user asks for Hinglish/Hindi captions, captions are **English**:
1. `python3 scripts/phrases.py s.json phrases.json` → timed phrases cut at real pauses (printed table).
2. Fill each phrase's `"en"` with a short, correct English rendering of `"src"`: same meaning as the
   speaker, technical terms exact (covariance, R², SST…), ≤ ~7 words, natural English, no filler
   ("theek hai" → `""`). Translate the phrase you see; never shift `start`/`end` and never move words
   between phrases (that is what desyncs captions). You may merge two adjacent phrases (start of the
   first, end of the second) if a sentence needs it.
3. `$PY scripts/captions.py phrases.json capdir --text-key en --dur DUR --words s.json --keywords "..." --pop-words "..."`

Hinglish captions (only when asked): write Roman-script Hinglish in `captions.json` with **one caption
word per spoken word** in each line, using that line's word times from `s.json`, then run captions.py
with `--words s.json` (word timings are used only when the counts match, otherwise the line is spread
by word length). Correct technical terms (e.g. speaker says "zero variance" meaning covariance → write
"covariance"), and mention such corrections in the report.

Verify sync: grab stills at 6+ word start times from `s.json` and check that the highlighted word /
caption line matches what is being said at that moment.

### 7. Audio + watermark
- `$PY scripts/make_audio_assets.py audiodir --dur <DUR+4>` (vary `--seed/--bpm` per video).
- `$PY scripts/watermark.py LOGO wm.png --width 250` - truly transparent, no badge (users reject
  white/black boxes behind logos). View the result over the actual frame.

### 8. Motion graphics (when asked, or when the topic is visual/mathematical)
Read `scripts/mg_engine.py` docstring (the style is fixed: dark neon showreel look, glow, eased
kinetic type, particles, grid, per-concept colours, real maths formulas). Copy
`examples/r2_scenes.py` as a template and write scenes synced to the caption times (each spoken idea →
its visual: chips for headings, formula reveals, animated charts/bars/gauges, a takeaway card).
Use real numbers computed from the scene's data. Preview stills
(`$PY scenes.py preview 2,10,30 prev`) and look for overlaps with the watermark corner, missing
glyphs (use UNI font or `formula()` for ŷ/ȳ), and text collisions; fix, then render in background:
`$PY scenes.py render DUR mg.mp4`. Size = 1080×(top_h-120) so captions stay on the split line.

### 9. Final mix
`python3 scripts/make_reel.py reel.json` with input short, captions_dir, audio_dir, joins, optional
mg, watermark → `<name> - Reel Edit.mp4` (keep the plain short too). Then verify:
stills at 4+ times (captions, highlight, watermark, MG), `ffmpeg -af volumedetect` (max ≈ −8 dB, no
clipping), duration.

### 9b. Hook title card + thumbnail (always)
Every reel opens with a hook title card that doubles as the thumbnail/cover frame:
`$PY scripts/title_card.py REEL.mp4 REEL.mp4 --title "<TOPIC>" --kicker "IN 30 SECONDS" --lines "<Q1?>,<Q2?>,<Q3?>" --pill "<THE HOOK/TRICK>"`
- Title = the concept (≤12 chars); kicker = duration promise; lines = 1–4 short curiosity questions
  or outcomes the short answers (≤10 chars each, shown in neon green/pink/yellow/purple);
  pill = the hook angle in the caption language (e.g. "THE 2-FRIENDS TRICK" / "DO DOST WALA TRICK").
- Card shows for 1.8 s and fades; audio and duration are unchanged so captions/MG stay in sync.
  Keep `--thumb-at` (default 0.5 s) before the first caption word so the cover is clean.
- Writes `<reel> - Thumbnail.jpg`. View it, and tell the user to pick 0:00.5 as the YouTube Shorts
  cover frame or upload the JPG as the Instagram reel cover.

### 10. Viral names + posting copy
Rename the finals using `references/viral_copy.md` (hook + duration + keyword + language + #Shorts;
filesystem-safe: no `/ : ? * " < > |`). On request write the YouTube title/description/tags and the
Instagram caption/hashtags from the same reference. Explain briefly that filenames only seed the YouTube
title; reach comes from title, caption, hashtags, hook and retention.

## Report
Give the final file links, the caption language and any `??`/corrected lines, which lecture timestamps were used and why, what was verified (stills,
re-transcription, loudness) and what was not (no full real-time watch), and confirm temp cleanup and
that originals are untouched.
