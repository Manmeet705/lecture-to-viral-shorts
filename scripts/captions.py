"""Reel-style word-by-word highlighted captions rendered as transparent PNGs
(works with ffmpeg builds that lack libass/drawtext).
  captions.py CAPTIONS.json OUTDIR --dur SECONDS [--words SHORT_TRANSCRIPT.json]
              [--keywords "SST,SSR,R²"] [--pop-words "SST,SSR,SSE,R²"]
CAPTIONS.json: [{"start":0.0,"end":3.86,"text":"Isko hum bolenge Sum of Squares Total (SST)"}, ...]
  times are seconds in the SHORT; text is your cleaned Roman-script Hinglish.
--words: transcribe.py output of the short itself; its word timings place each
  caption word (otherwise words are spread evenly over the line).
Writes OUTDIR/list.txt (ffconcat, overlay at y = top_h - 120), OUTDIR/pops.json
(times of key-term words, for pop sound effects).
Style: 2-3 words at a time, white bold with black stroke on a dark rounded bar,
active word on an orange pill, keywords in yellow.
"""
import argparse, json, os, re
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument("captions"); ap.add_argument("outdir")
ap.add_argument("--dur", type=float, required=True); ap.add_argument("--words")
ap.add_argument("--keywords", default=""); ap.add_argument("--pop-words", default="")
ap.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Black.ttf")
ap.add_argument("--active", default="255,90,40"); ap.add_argument("--keycolor", default="255,214,0")
a = ap.parse_args()
segs = json.load(open(a.captions))
wt = [tuple(w[:2]) for s in json.load(open(a.words)) for w in s["words"]] if a.words else []
strip = lambda w: re.sub(r"^[(\"']+|[)\"',.?!:;]+$", "", w)
KEYS = {k.strip().lower() for k in a.keywords.split(",") if k.strip()}
POPS = {k.strip().lower() for k in a.pop_words.split(",") if k.strip()}
words = []
for sg in segs:
    s, e = sg["start"], sg["end"]; toks = sg["text"].split(); n = len(toks)
    ww = [x for x in wt if s - .05 <= x[0] < e]
    for i, t in enumerate(toks):
        st = ww[min(int(i * len(ww) / n), len(ww) - 1)][0] if ww else s + (e - s) * i / n
        words.append({"t": t, "s": max(st, s), "seg_end": e})
for i, w in enumerate(words):
    nx = words[i + 1]["s"] if i + 1 < len(words) else w["seg_end"]
    w["e"] = min(nx, w["seg_end"]) if nx > w["s"] else w["seg_end"]
chunks, cur = [], []
for i, w in enumerate(words):
    cur.append(i); txt = " ".join(words[j]["t"] for j in cur)
    seg_break = i + 1 < len(words) and words[i + 1]["seg_end"] != w["seg_end"]
    if len(cur) >= 3 or len(txt) > 16 or seg_break or i == len(words) - 1 or w["t"][-1] in ",.?!":
        chunks.append(cur); cur = []
F = ImageFont.truetype(a.font, 62); FB = ImageFont.truetype(a.font, 70)
ACT = tuple(map(int, a.active.split(","))); KC = tuple(map(int, a.keycolor.split(",")))
W, H = 1080, 240; os.makedirs(a.outdir, exist_ok=True)
def render(chunk, act, fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    toks = [words[j]["t"].upper() for j in chunk]; fonts = [FB if j == act else F for j in chunk]
    ws = [d.textlength(t, font=f) for t, f in zip(toks, fonts)]; gap = 22
    tot = sum(ws) + gap * (len(ws) - 1); x = (W - tot) / 2
    d.rounded_rectangle([x - 30, H / 2 - 62, x + tot + 30, H / 2 + 62], radius=30, fill=(10, 10, 25, 170))
    for j, t, f, wd in zip(chunk, toks, fonts, ws):
        bb = d.textbbox((0, 0), t, font=f); y = H / 2 - (bb[1] + bb[3]) / 2
        if j == act:
            d.rounded_rectangle([x - 12, H / 2 - 52, x + wd + 12, H / 2 + 52], radius=18, fill=ACT + (255,)); col = (255, 255, 255)
        else:
            col = KC if strip(words[j]["t"]).lower() in KEYS else (255, 255, 255)
        d.text((x, y), t, font=f, fill=col, stroke_width=5, stroke_fill=(0, 0, 0)); x += wd + gap
    im.save(fn)
Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(os.path.join(a.outdir, "blank.png"))
L = ["ffconcat version 1.0"]; t = 0.0; k = 0; pops = []
for c in chunks:
    for j in c:
        st = words[j]["s"]; en = words[j]["e"] if j != c[-1] else max(words[j]["e"], st + .25)
        if st > t + .02: L += ["file blank.png", f"duration {st - t:.3f}"]; t = st
        fn = f"c{k:04d}.png"; render(c, j, os.path.join(a.outdir, fn)); k += 1
        if strip(words[j]["t"]).lower() in POPS: pops.append(round(st, 2))
        L += [f"file {fn}", f"duration {max(en - t, .04):.3f}"]; t = max(en, t + .04)
L += ["file blank.png", f"duration {max(a.dur - t, .1):.3f}", "file blank.png"]
open(os.path.join(a.outdir, "list.txt"), "w").write("\n".join(L) + "\n")
json.dump(pops, open(os.path.join(a.outdir, "pops.json"), "w"))
print(f"{len(chunks)} caption groups, {k} frames, pops at {pops}")
