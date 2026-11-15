"""Inspect a long video.
  probe.py info  VIDEO
  probe.py sheet VIDEO OUT.jpg [--start S] [--end E] [--every SEC] [--cols 6]
      contact sheet of frames (to find topics on screen and the webcam box)
  probe.py frame VIDEO T OUT.png       full-resolution frame at time T (to measure crops)
"""
import argparse, json, subprocess, math
def dur(v):
    o = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=width,height,codec_type","-of","json",v],capture_output=True,text=True,check=True)
    return json.loads(o.stdout)
ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("video"); ap.add_argument("rest", nargs="*")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float); ap.add_argument("--every", type=float, default=120); ap.add_argument("--cols", type=int, default=6)
a = ap.parse_args()
if a.cmd == "info":
    print(json.dumps(dur(a.video), indent=1))
elif a.cmd == "sheet":
    d = float(dur(a.video)["format"]["duration"]); end = a.end or d
    n = max(1, int((end - a.start) // a.every)); rows = math.ceil(n / a.cols)
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(a.start),"-t",str(end-a.start),"-i",a.video,"-vf",f"fps=1/{a.every},scale=480:-1,tile={a.cols}x{rows}","-frames:v","1",a.rest[0]],check=True)
    print(f"tiles left→right, top→bottom; tile k is at t = {a.start} + k*{a.every} s")
elif a.cmd == "frame":
    subprocess.run(["ffmpeg","-v","error","-y","-ss",a.rest[0],"-i",a.video,"-frames:v","1",a.rest[1]],check=True)
