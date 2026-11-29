"""Split a SHORT's transcript into timed caption phrases for translation.
  phrases.py SHORT_TRANSCRIPT.json PHRASES.json [--offset 0] [--max-dur 2.6] [--max-words 7] [--gap .3]
Input: transcribe.py output of the finished short (times = seconds in the short).
Output: [{"start","end","src","en":""}, ...] and a printed table.

Every phrase boundary is a real pause / punctuation / length limit taken from whisper's
word timestamps, so a caption written for a phrase appears exactly while that phrase is
spoken. The agent then fills "en" with a short, correct ENGLISH rendering of "src"
(same meaning, technical terms exact, <= ~7 words; may be "" for filler like "theek hai"),
and passes the file to captions.py with --text-key en. Never move start/end by hand.
"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--offset", type=float, default=0.0, help="subtract from times (if transcript is in source time)")
ap.add_argument("--max-dur", type=float, default=2.6); ap.add_argument("--max-words", type=int, default=7)
ap.add_argument("--gap", type=float, default=.3); ap.add_argument("--min-words", type=int, default=3)
a = ap.parse_args()
ws = [[w[0] - a.offset, w[1] - a.offset, w[2]] for s in json.load(open(a.inp)) for w in s["words"]]
ws.sort(key=lambda w: w[0])
out, cur = [], []
for i, w in enumerate(ws):
    cur.append(w)
    nxt = ws[i + 1] if i + 1 < len(ws) else None
    brk = (nxt is None or nxt[0] - w[1] > a.gap or (w[2][-1:] in ",.?!।" and len(cur) >= a.min_words) or
           len(cur) >= a.max_words or (nxt[1] - cur[0][0]) > a.max_dur)
    if brk:
        out.append({"start": round(cur[0][0], 2), "end": round(cur[-1][1] + .15 if nxt is None else min(cur[-1][1] + .15, nxt[0]), 2),
                    "src": " ".join(x[2] for x in cur), "en": ""}); cur = []
# merge tiny fragments (<= 2 words) into the closer neighbour when there is no real pause
i = 0
while i < len(out):
    p = out[i]
    if len(p["src"].split()) <= 2 and len(out) > 1:
        prev_gap = p["start"] - out[i - 1]["end"] if i > 0 else 9
        next_gap = out[i + 1]["start"] - p["end"] if i + 1 < len(out) else 9
        j = i - 1 if prev_gap <= next_gap else i + 1
        if min(prev_gap, next_gap) <= a.gap:
            q = out[j]; lo, hi = (q, p) if j < i else (p, q)
            out[min(i, j)] = {"start": lo["start"], "end": hi["end"], "src": lo["src"] + " " + hi["src"], "en": ""}
            del out[max(i, j)]; i = max(min(i, j) - 1, 0); continue
    i += 1
json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)
for p in out: print(f"{p['start']:6.2f}-{p['end']:6.2f}  {p['src']}")
print(f"{len(out)} phrases -> {a.out}")
