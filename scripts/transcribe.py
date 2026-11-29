"""Robust word-timestamped transcript with faster-whisper (no silent drop-outs).
  transcribe.py MEDIA OUT.json [--start S --dur D] [--model large-v3-turbo] [--fallback medium,small]
                [--lang hi] [--chunk 20] [--beam 5]
Times in OUT.json are absolute (seconds in MEDIA).

Why this exists: a single whisper pass over Hinglish lecture audio often (a) stops emitting
text after a few seconds, (b) hallucinates garbage Devanagari, or (c) squeezes many words onto
one timestamp. This script prevents that:
  1. Silero VAD (built into faster-whisper) finds speech; speech is grouped into
     independent chunks of <= --chunk seconds split at pauses, so one bad chunk can
     never swallow the rest of the clip.
  2. Each chunk is transcribed on its own (no carried context) and QUALITY-CHECKED:
     word coverage of the speech, mean word probability, avg_logprob, compression
     ratio (repetition), stacked word timestamps.
  3. Weak chunks are retried with the fallback models / auto language and the best
     attempt is kept. Chunks that still fail are marked "ok": false and listed in
     OUT.review.txt - re-check those by ear (probe.py) before writing captions.

Models (CPU, int8): large-v3-turbo = best accuracy/speed for Hindi/Hinglish (default);
medium = fallback; small = only for a quick topic scan of long lectures (--model small).
Hinglish with --lang hi gives Devanagari+English mixed text; captions are written by the
agent from this (see SKILL.md step 6). Output: list of segments
  {"start","end","text","ok","model","words":[[start,end,word,prob],...]}
"""
import argparse, json, os, re, subprocess, sys, tempfile, zlib
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from faster_whisper.vad import VadOptions, get_speech_timestamps

ap = argparse.ArgumentParser(); ap.add_argument("media"); ap.add_argument("out")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--dur", type=float)
ap.add_argument("--model", default="large-v3-turbo"); ap.add_argument("--fallback", default="medium,small")
ap.add_argument("--lang", default="hi", help="'auto' to let whisper detect")
ap.add_argument("--chunk", type=float, default=20.0); ap.add_argument("--beam", type=int, default=5)
ap.add_argument("--quiet", action="store_true")
a = ap.parse_args()
SR = 16000
tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else []) + \
      ["-i", a.media, "-vn", "-ac", "1", "-ar", str(SR), tmp]
subprocess.run(cmd, check=True)
audio = decode_audio(tmp, sampling_rate=SR); os.unlink(tmp)
total = len(audio) / SR

# ---- 1. VAD -> independent chunks split at pauses ----
vad = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=300, speech_pad_ms=200, threshold=.4))
speech = [(v["start"] / SR, v["end"] / SR) for v in vad]
chunks, cur = [], None
for s, e in speech:
    while e - s > a.chunk:                       # very long speech run: hard split
        if cur: chunks.append(cur); cur = None
        chunks.append([s, s + a.chunk, [(s, s + a.chunk)]]); s += a.chunk - .5
    if cur and (e - cur[0] <= a.chunk):
        cur[1] = e; cur[2].append((s, e))
    else:
        if cur: chunks.append(cur)
        cur = [s, e, [(s, e)]]
if cur: chunks.append(cur)

# ---- 2. transcribe + quality check ----
_models = {}
def model(name):
    if name not in _models:
        if not a.quiet: print(f"[load {name}]", file=sys.stderr, flush=True)
        _models[name] = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    return _models[name]

def attempt(name, lang, s, e):
    pad = .15; s0, e0 = max(0, s - pad), min(total, e + pad)
    segs, _ = model(name).transcribe(audio[int(s0 * SR):int(e0 * SR)], language=None if lang == "auto" else lang,
                                     beam_size=a.beam, word_timestamps=True, vad_filter=False,
                                     condition_on_previous_text=False, temperature=[0, .2, .4, .6],
                                     compression_ratio_threshold=2.2, log_prob_threshold=-1.0, no_speech_threshold=.6)
    out = []
    for sg in segs:
        ws = [[round(w.start + s0, 2), round(w.end + s0, 2), w.word.strip(), round(w.probability, 3)]
              for w in (sg.words or []) if w.word.strip()]
        ws = [w for w in ws if s - .3 <= w[0] <= e + .3]
        if ws: out.append({"text": sg.text.strip(), "lp": sg.avg_logprob, "cr": sg.compression_ratio, "words": ws})
    return out

def score(res, spans):
    ws = [w for r in res for w in r["words"]]
    sp = sum(e - s for s, e in spans)
    if not ws or sp <= 0: return 0.0, "no words"
    cov = min(1.0, sum(min(w[1] - w[0], 1.2) for w in ws) / sp)
    prob = float(np.mean([w[3] for w in ws]))
    lp = float(np.mean([r["lp"] for r in res])); cr = max(r["cr"] for r in res)
    stack = max(sum(1 for x in ws if abs(x[0] - w[0]) < .02) for w in ws)     # many words on one timestamp
    txt = " ".join(w[2] for w in ws); rep = len(zlib.compress(txt.encode())) / max(len(txt.encode()), 1)
    issues = [m for m, bad in [("low coverage %.2f" % cov, cov < .45), ("low prob %.2f" % prob, prob < .5),
              ("low logprob %.2f" % lp, lp < -.9), ("repetition", cr > 2.4 or (len(txt) > 40 and rep < .35)),
              ("stacked timestamps", stack >= 4)] if bad]
    q = cov * prob * (0.4 if issues else 1.0)
    return q, "; ".join(issues)

segments, review = [], []
plan = [(a.model, a.lang)] + [(m, a.lang) for m in a.fallback.split(",") if m] + [(a.model, "auto")]
for i, (cs, ce, spans) in enumerate(chunks):
    best = None
    for name, lang in plan:
        res = attempt(name, lang, cs, ce); q, why = score(res, spans)
        if best is None or q > best[0]: best = (q, why, res, name)
        if not why: break
        if not a.quiet: print(f"  chunk {cs + a.start:.1f}-{ce + a.start:.1f} {name}/{lang}: {why} -> retry", file=sys.stderr, flush=True)
    q, why, res, name = best
    ok = not why
    if not ok: review.append(f"{cs + a.start:8.2f}-{ce + a.start:8.2f}  {why}  (best: {name})")
    for r in res:
        ws = [[round(w[0] + a.start, 2), round(w[1] + a.start, 2), w[2], w[3]] for w in r["words"]]
        segments.append({"start": ws[0][0], "end": ws[-1][1], "text": r["text"], "ok": ok, "model": name, "words": ws})
        if not a.quiet: print(f"{ws[0][0]:8.2f} {ws[-1][1]:8.2f} {'  ' if ok else '?? '}{r['text']}", flush=True)

segments.sort(key=lambda s: s["start"])
json.dump(segments, open(a.out, "w"), ensure_ascii=False, indent=0)
rv = os.path.splitext(a.out)[0] + ".review.txt"
open(rv, "w").write("\n".join(review) + ("\n" if review else ""))
sp = sum(e - s for _, _, sps in chunks for s, e in sps)
print(f"[done] {len(chunks)} chunks, {sp:.1f}s speech, {len(review)} need review -> {rv}", file=sys.stderr)
