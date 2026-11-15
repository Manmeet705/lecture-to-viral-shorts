"""Final reel mix: captions + background music + sound effects + flash transitions +
optional motion-graphics top panel + transparent watermark. Never overwrites the input.
  make_reel.py CONFIG.json
CONFIG:
{ "input": "/abs/Short.mp4",            # output of cut_portrait.py
  "out": "/abs/Short - Reel Edit.mp4",
  "captions_dir": "/abs/tmp/cap",       # from captions.py (optional)
  "caption_y": 1060,                    # = top_h - 120, centres captions on the split line
  "audio_dir": "/abs/tmp/audio",        # from make_audio_assets.py (optional)
  "music_volume": 0.13,
  "joins": [15.6, 34.6],                # from cut_portrait.py: whoosh + white flash at each
  "mg": "/abs/tmp/mg.mp4",              # optional motion graphics (1080 x top_h-120), placed at 0,0
  "watermark": "/abs/tmp/wm.png",       # from watermark.py (optional), drawn last, top-right
  "watermark_margin": 22 }
"""
import json, os, subprocess, sys
c = json.load(open(sys.argv[1]))
assert os.path.abspath(c["input"]) != os.path.abspath(c["out"]), "out must differ from input"
D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c["input"]], capture_output=True, text=True).stdout)
joins = c.get("joins", []); ad = c.get("audio_dir"); args = ["ffmpeg", "-v", "error", "-y", "-i", c["input"]]; n = 1
vf = []; cur = "0:v"
def add(*a):
    global n; args.extend(a); n += 1; return n - 1
if c.get("mg"):
    i = add("-i", c["mg"]); vf.append(f"[{cur}][{i}:v]overlay=0:0:eof_action=pass[vmg]"); cur = "vmg"
if c.get("captions_dir"):
    i = add("-f", "concat", "-safe", "0", "-i", os.path.join(c["captions_dir"], "list.txt"))
    vf.append(f"[{i}:v]format=rgba[cap];[{cur}][cap]overlay=0:{c.get('caption_y', 1060)}:eof_action=pass[vcap]"); cur = "vcap"
if c.get("watermark"):
    m = c.get("watermark_margin", 22); i = add("-i", c["watermark"]); vf.append(f"[{cur}][{i}:v]overlay=W-w-{m}:{m}[vwm]"); cur = "vwm"
flash = "".join(f",drawbox=c=white@0.5:t=fill:enable='between(t,{j - .06},{j + .06})'" for j in joins)
vf.append(f"[{cur}]null{flash},format=yuv420p[v]")
af = ["[0:a]volume=1.0[a0]"]; labs = "[a0]"
if ad:
    i = add("-i", os.path.join(ad, "music.wav"))
    af.append(f"[{i}:a]volume={c.get('music_volume', .13)},afade=in:d=1.5,afade=out:st={max(D - 2, 0)}:d=2,atrim=0:{D}[mus]"); labs += "[mus]"
    pops = json.load(open(os.path.join(c["captions_dir"], "pops.json"))) if c.get("captions_dir") else []
    for f, t, v in [("whoosh.wav", j, .45) for j in [0] + joins] + [("pop.wav", p, .5) for p in pops]:
        i = add("-i", os.path.join(ad, f)); af.append(f"[{i}:a]adelay={int(t * 1000)}:all=1,volume={v}[s{i}]"); labs += f"[s{i}]"
k = labs.count("[")
af.append(f"{labs}amix=inputs={k}:normalize=0,alimiter=limit=0.95[au]" if k > 1 else f"{labs}anull[au]")
args += ["-filter_complex", ";".join(vf + af), "-map", "[v]", "-map", "[au]", "-t", str(D), "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", c["out"]]
subprocess.run(args, check=True); print("wrote", c["out"])
