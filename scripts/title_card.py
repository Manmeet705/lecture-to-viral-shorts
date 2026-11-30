"""Hook title card at the start of a reel + thumbnail JPG of that frame.
  title_card.py REEL.mp4 OUT.mp4 --title "COVARIANCE" --kicker "IN 30 SECONDS"
      --lines "POSITIVE?,NEGATIVE?,ZERO?" --pill "THE 2-FRIENDS TRICK"
      [--dur 1.8] [--thumb-at 0.5] [--thumb OUT.jpg] [--card-only CARD.png]
Overlays a full-frame card (dark translucent veil, white title, cyan kicker, up to 4 neon
glowing hook lines, orange pill) for --dur seconds, fading out over the last 0.4 s; audio is
copied untouched and duration stays the same, so caption/MG sync is unaffected.
Also writes "<OUT without .mp4> - Thumbnail.jpg" (frame at --thumb-at) for the YouTube Shorts
cover / Instagram reel cover. OUT may equal REEL only for a reel YOU produced (written via a
temp file). Keep the hook short: title <= 12 chars, lines <= 10 chars, pill <= 22 chars.
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser(); ap.add_argument("reel"); ap.add_argument("out")
ap.add_argument("--title", required=True); ap.add_argument("--kicker", default="")
ap.add_argument("--lines", default=""); ap.add_argument("--pill", default="")
ap.add_argument("--dur", type=float, default=1.8); ap.add_argument("--thumb-at", type=float, default=0.5)
ap.add_argument("--thumb"); ap.add_argument("--card-only")
ap.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Black.ttf")
a = ap.parse_args()

W, H = 1080, 1920
NEON = [(61, 255, 160), (255, 61, 127), (255, 214, 0), (160, 123, 255)]
F = lambda s: ImageFont.truetype(a.font, int(s))
def fit(d, txt, size, maxw):
    while size > 30 and d.textlength(txt, font=F(size)) > maxw: size -= 4
    return F(size)

im = Image.new("RGBA", (W, H), (5, 8, 30, 215)); d = ImageDraw.Draw(im)
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
T = lambda dr, xy, t, f, c, **k: dr.text(xy, t, font=f, fill=c, anchor="mm", **k)
lines = [x.strip() for x in a.lines.split(",") if x.strip()][:4]
y = 330
T(d, (W / 2, y), a.title.upper(), fit(d, a.title.upper(), 124, 960), (240, 244, 255), stroke_width=6, stroke_fill=(0, 0, 0))
if a.kicker: y += 115; T(d, (W / 2, y), a.kicker.upper(), fit(d, a.kicker.upper(), 70, 900), (61, 214, 255), stroke_width=4, stroke_fill=(0, 0, 0))
y += 115
LY = []
for i, t in enumerate(lines):
    f = fit(d, t.upper(), 118, 940); c = NEON[i % len(NEON)]; LY.append((t.upper(), f, c, y))
    T(g, (W / 2, y), t.upper(), f, c + (255,)); y += 140
glow = glow.filter(ImageFilter.GaussianBlur(18)); im = Image.alpha_composite(im, glow); d = ImageDraw.Draw(im)
for t, f, c, yy in LY: T(d, (W / 2, yy), t, f, c, stroke_width=5, stroke_fill=(0, 0, 0))
if a.pill:
    f = fit(d, a.pill.upper(), 56, 760); pw = d.textlength(a.pill.upper(), font=f) + 110; py = y - 10
    d.rounded_rectangle([W / 2 - pw / 2, py, W / 2 + pw / 2, py + 120], radius=60, fill=(255, 90, 40, 255))
    T(d, (W / 2, py + 60), a.pill.upper(), f, (255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
if y > 1150: print("warning: card runs into the webcam/caption area; shorten or drop a line", file=sys.stderr)

tmpd = tempfile.mkdtemp(prefix="tcard_"); card = a.card_only or os.path.join(tmpd, "card.png"); im.save(card)
if a.card_only: print(card); sys.exit()
tmpv = os.path.join(tmpd, "out.mp4"); fo = max(a.dur - .4, 0)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.reel, "-loop", "1", "-t", str(a.dur), "-i", card, "-filter_complex",
                f"[1:v]format=rgba,fade=out:st={fo}:d=0.4:alpha=1[c];[0:v][c]overlay=0:0:eof_action=pass,format=yuv420p[v]",
                "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy",
                "-movflags", "+faststart", tmpv], check=True)
os.replace(tmpv, a.out)
thumb = a.thumb or os.path.splitext(a.out)[0] + " - Thumbnail.jpg"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.thumb_at), "-i", a.out, "-frames:v", "1", "-q:v", "2", thumb], check=True)
os.remove(card); os.rmdir(tmpd)
print(f"wrote {a.out}\nthumbnail {thumb} (cover frame at {a.thumb_at}s)")
