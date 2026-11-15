"""Cut clips from the long video and join them into a 1080x1920 split portrait short:
top = shared screen, bottom = presenter webcam.
  cut_portrait.py CONFIG.json
CONFIG:
{ "source": "/abs/lecture.mp4",
  "out": "/abs/Short.mp4",
  "screen_crop": [1540,1080,0,0],     # w,h,x,y of the shared screen in the source (exclude webcam)
  "cam_crop":    [289,198,1590,882],  # w,h,x,y around the presenter's face (aspect ~ 1080:bottom_h)
  "top_h": 1180,                      # bottom gets 1920-top_h
  "pad_color": "0x101010",
  "clips": [[3517.6,15.6],[3043.6,19.0]]   # [start, duration] in source seconds, in story order
}
Prints the join times (seconds in the short) - pass them to make_reel.py as joins.
"""
import json, subprocess, sys, tempfile, os
c = json.load(open(sys.argv[1]))
sw, sh, sx, sy = c["screen_crop"]; cw, ch, cx, cy = c["cam_crop"]
top = c.get("top_h", 1180); bot = 1920 - top; pad = c.get("pad_color", "0x101010")
tmpd = tempfile.mkdtemp(prefix="cutp_"); parts = []; joins = []; t = 0
for i, (ss, d) in enumerate(c["clips"]):
    e = max(d - .25, 0); p = os.path.join(tmpd, f"p{i}.mp4")
    fc = (f"[0:v]split[a][b];[a]crop={sw}:{sh}:{sx}:{sy},scale=1080:{top}:force_original_aspect_ratio=decrease,"
          f"pad=1080:{top}:(ow-iw)/2:(oh-ih)/2:color={pad}[t];[b]crop={cw}:{ch}:{cx}:{cy},scale=1080:{bot}:flags=lanczos[w];"
          f"[t][w]vstack,format=yuv420p,fps=30,fade=in:st=0:d=0.25,fade=out:st={e}:d=0.25[v];"
          f"[0:a]aresample=48000,afade=in:d=0.2,afade=out:st={e}:d=0.25[au]")
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(ss),"-t",str(d),"-i",c["source"],"-filter_complex",fc,"-map","[v]","-map","[au]",
                    "-c:v","libx264","-crf","19","-preset","medium","-c:a","aac","-b:a","160k",p], check=True)
    parts.append(p); t += d; joins.append(round(t, 2))
lst = os.path.join(tmpd, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy","-movflags","+faststart",c["out"]], check=True)
for p in parts + [lst]: os.unlink(p)
os.rmdir(tmpd)
print(json.dumps({"out": c["out"], "duration": round(t, 2), "joins": joins[:-1]}))
