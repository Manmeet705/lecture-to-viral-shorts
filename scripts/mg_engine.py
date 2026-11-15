"""Neon "motion-designer showreel" maths motion graphics engine (PIL + numpy -> ffmpeg).
Renders the TOP panel of the portrait short (default 1080x1060, i.e. everything above
the caption line) so the presenter webcam and captions stay visible below.

Style rules (keep every scene in this look):
  * deep navy radial-gradient background, perspective grid floor drifting toward the
    viewer, floating faint maths symbols, twinkling particles; bottom fades to the pad color
  * every stroke/dot/text has an additive neon glow (two blur passes)
  * one colour per concept (CY cyan, PINK, GREEN, ORANGE, PURPLE, GOLD) used consistently
  * motion is always eased: back-out pops for points/letters, ease-in-out for line draws,
    elastic for reveals/needles, staggered timing (0.03-0.12 s) for groups
  * kinetic typography: chips (pill headers), letter-by-letter titles, word-by-word lines
  * formulas set in Times italic with real hats/bars/sub/superscripts, revealed per symbol
  * keep the top ~140 px right side free for the watermark; headers at y≈172

Write a scenes file that does `from mg_engine import *`, defines scene(t)->PIL.Image
(build a Frame(t), draw, return fr.render()), then calls run(scene).
  python scenes.py render DUR OUT.mp4
  python scenes.py preview 1.5,8,20 PREFIX     (PNG stills to check layout)
Sync scene timings to the short's caption/transcript times.
"""
import sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1060, 30
PAD = (16, 16, 16)
SUP = "/System/Library/Fonts/Supplemental/"
def F(name, s): return ImageFont.truetype(SUP + name, int(s))
BLACK = lambda s: F("Arial Black.ttf", s)
BOLD = lambda s: F("Arial Bold.ttf", s)
UNI = lambda s: F("Arial Unicode.ttf", s)
MATH_I = lambda s: F("Times New Roman Italic.ttf", s)
MATH_R = lambda s: F("Times New Roman.ttf", s)
MATH_BI = lambda s: F("Times New Roman Bold Italic.ttf", s)
CY = (61, 214, 255); PINK = (255, 61, 127); GREEN = (61, 255, 160)
ORANGE = (255, 176, 32); PURPLE = (160, 123, 255); WHITE = (240, 244, 255); GOLD = (255, 214, 0)

# ---- easing / timing ----
def cl(x): return max(0.0, min(1.0, x))
def prog(t, a, b): return cl((t - a) / (b - a)) if b > a else float(t >= a)
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x):
    x = cl(x); c1 = 1.70158; return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2
def elastic(x):
    x = cl(x)
    return x if x in (0, 1) else 2 ** (-10 * x) * math.sin((x * 10 - .75) * 2 * math.pi / 3) + 1
def win(t, a, b, fi=.35, fo=.35): return min(eo(prog(t, a, a + fi)), 1 - eio(prog(t, b - fo, b)))
def rgba(c, a): return (c[0], c[1], c[2], int(255 * cl(a)))
def mix(c1, c2, k): return tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))

# ---- background ----
_yy, _xx = np.mgrid[0:H, 0:W]
_r = np.sqrt(((_xx - W / 2) / W) ** 2 + ((_yy - H * .42) / H) ** 2)
_k = np.clip(_r * 1.6, 0, 1)[..., None]
_bg = np.array([14, 18, 52]) * (1 - _k) + np.array([4, 5, 14]) * _k
_f = np.clip((_yy - (H - 140)) / 140, 0, 1)[..., None]
_bg = _bg * (1 - _f) + np.array(PAD) * _f
BG = Image.fromarray(_bg.astype(np.uint8)).convert("RGBA")
_rng = np.random.default_rng(7)
PART = [(_rng.uniform(0, W), _rng.uniform(0, H), _rng.uniform(1, 3), _rng.uniform(-8, 8), _rng.uniform(-22, -6), _rng.uniform(0, 6.28)) for _ in range(70)]
SYMS = [(_rng.uniform(40, W - 40), _rng.uniform(60, H - 160), s, _rng.uniform(26, 54), _rng.uniform(0, 6.28)) for s in "Σ∫π∂√∞θλΔμσ²"]
def background(t):
    im = BG.copy(); d = ImageDraw.Draw(im, "RGBA"); hor = 640
    for i in range(-12, 13): d.line([(W / 2 + i * 60, hor), (W / 2 + i * 260, H)], fill=(80, 90, 255, 22), width=1)
    off = (t * .6) % 1
    for j in range(10):
        z = (j + off) / 10; y = hor + (H - hor) * z ** 2; d.line([(0, y), (W, y)], fill=(80, 90, 255, int(10 + 30 * z)), width=1)
    for (x, y, s, f, ph) in SYMS:
        d.text((x + 10 * math.sin(t * .3 + ph), y + 8 * math.cos(t * .25 + ph)), s, font=MATH_R(f), fill=(140, 150, 255, int(18 + 10 * math.sin(t * .8 + ph))), anchor="mm")
    for (x, y, r, vx, vy, ph) in PART:
        px = (x + vx * t) % W; py = (y + vy * t) % H
        d.ellipse([px - r, py - r, px + r, py + r], fill=(150, 200, 255, int(60 + 50 * math.sin(t * 2 + ph))))
    return im

# ---- frame with glow layer ----
class Frame:
    def __init__(s, t):
        s.t = t; s.bg = background(t)
        s.glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s.g = ImageDraw.Draw(s.glow, "RGBA")
        s.top = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.top, "RGBA")
    def line(s, p0, p1, c, a=1, w=5, glow=True, p=1.0):
        if a <= 0 or p <= 0: return
        p1 = (p0[0] + (p1[0] - p0[0]) * p, p0[1] + (p1[1] - p0[1]) * p)
        if glow: s.g.line([p0, p1], fill=rgba(c, a), width=w + 6)
        s.d.line([p0, p1], fill=rgba(mix(c, WHITE, .35), a), width=w)
    def dash(s, p0, p1, c, a=1, w=3, p=1.0, seg=18, t0=0):
        D = math.dist(p0, p1); L = D * p
        if L <= 0 or a <= 0: return
        ux, uy = (p1[0] - p0[0]) / D, (p1[1] - p0[1]) / D; x = -(-(t0 * 40) % (2 * seg))
        while x < L:
            a0, a1 = max(x, 0), min(x + seg, L)
            if a1 > a0: s.line((p0[0] + ux * a0, p0[1] + uy * a0), (p0[0] + ux * a1, p0[1] + uy * a1), c, a, w)
            x += 2 * seg
    def dot(s, p, r, c, a=1):
        if a <= 0 or r <= 0: return
        x, y = p; s.g.ellipse([x - 2 * r, y - 2 * r, x + 2 * r, y + 2 * r], fill=rgba(c, a * .8))
        s.d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(mix(c, WHITE, .5), a))
    def ring(s, p, r, c, a=1, w=4, start=0, ext=360):
        if a <= 0 or r <= 0: return
        x, y = p; box = [x - r, y - r, x + r, y + r]
        s.g.arc(box, start, start + ext, fill=rgba(c, a), width=w + 8)
        s.d.arc(box, start, start + ext, fill=rgba(mix(c, WHITE, .3), a), width=w)
    def bar(s, x0, y0, x1, y1, c, a=1, radius=20):
        if a <= 0 or x1 <= x0: return
        s.g.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=rgba(c, a * .8))
        s.d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=rgba(mix(c, (0, 0, 0), .25), a), outline=rgba(mix(c, WHITE, .4), a), width=3)
    def text(s, xy, txt, font, c, a=1, anchor="mm", glow=True, stroke=0):
        if a <= 0: return
        if glow: s.g.text(xy, txt, font=font, fill=rgba(c, a * .9), anchor=anchor)
        s.d.text(xy, txt, font=font, fill=rgba(c, a), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, int(200 * a)))
    def chip(s, cx, cy, txt, c, a=1, size=34):
        if a <= 0: return
        f = BLACK(size); w = s.d.textlength(txt, font=f) + 60; h = size + 34; sc = .85 + .15 * a
        w2, h2 = w * sc / 2, h * sc / 2
        s.g.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], radius=h2, outline=rgba(c, a), width=8)
        s.d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], radius=h2, fill=(8, 10, 30, int(220 * a)), outline=rgba(c, a), width=3)
        s.d.text((cx, cy + 2), txt, font=f, fill=rgba(WHITE, a), anchor="mm")
    def kinetic_title(s, t, txt, cx, cy, size, t0, c0=CY, c1=PINK, a=1, stagger=.03):
        f = BLACK(size); x = cx - s.d.textlength(txt, font=f) / 2
        for i, ch in enumerate(txt):
            p = back(prog(t, t0 + i * stagger, t0 + i * stagger + .5)); cw = s.d.textlength(ch, font=f)
            s.text((x + cw / 2, cy + (1 - p) * 50), ch, f, mix(c0, c1, i / max(len(txt) - 1, 1)), a * cl(p)); x += cw
    def kinetic_words(s, t, words, cx, cy, size, t0, a=1, step=.35, gold=()):
        f = BLACK(size); tot = sum(s.d.textlength(w, font=f) for w in words) + 24 * (len(words) - 1); x = cx - tot / 2
        for i, w in enumerate(words):
            p = back(prog(t, t0 + i * step, t0 + i * step + .5)); ww = s.d.textlength(w, font=f)
            s.text((x + ww / 2, cy + (1 - p) * 40), w, f, GOLD if w in gold else WHITE, a * cl(p)); x += ww + 24
    def render(s):
        out = Image.alpha_composite(s.bg, s.glow.filter(ImageFilter.GaussianBlur(14)))
        out = Image.alpha_composite(out, s.glow.filter(ImageFilter.GaussianBlur(4)))
        return Image.alpha_composite(out, s.top).convert("RGB")

# ---- formulas: list of tokens ----
V = lambda t, **kw: dict(t=t, k="v", **kw)    # italic variable (hat=1 / bar=1 decorations)
R_ = lambda t, **kw: dict(t=t, k="r", **kw)   # roman text / Σ / brackets
O = lambda t, **kw: dict(t=t, k="o", **kw)    # operator with spacing
Sb = lambda t, **kw: dict(t=t, k="s", **kw)   # subscript
Sp = lambda t, **kw: dict(t=t, k="p", **kw)   # superscript
def formula(fr, toks, cx, cy, size, p, a=1.0):
    """Reveal tokens left to right as p goes 0->1. Token key c=(r,g,b) colours it."""
    d = fr.d; items = []; x = 0
    for tk in toks:
        k = tk["k"]
        f = MATH_I(size) if k == "v" else (MATH_I(size * .55) if tk["t"].isalpha() else MATH_R(size * .55)) if k in "sp" else MATH_R(size)
        if k == "o": x += size * .12
        w = d.textlength(tk["t"], font=f) + (size * .12 if k == "o" else 2); items.append((x, f, tk, k)); x += w
    x0 = cx - x / 2; n = len(items)
    for i, (dx, f, tk, k) in enumerate(items):
        ap = eo(cl(p * (n + 3) - i)) * a
        if ap <= 0: continue
        c = tk.get("c", WHITE); y = cy + (1 - ap) * 30 + (size * .32 if k == "s" else -size * .38 if k == "p" else 0); px = x0 + dx
        fr.text((px, y), tk["t"], f, c, ap, anchor="lm")
        if tk.get("hat") or tk.get("bar"):
            tw = d.textlength(tk["t"], font=f); top = y - size * .52
            if tk.get("bar"): fr.line((px + 4, top), (px + tw + 2, top), c, ap, 3, glow=False)
            else:
                fr.line((px + 3, top + 6), (px + tw / 2 + 3, top - 4), c, ap, 3, glow=False)
                fr.line((px + tw / 2 + 3, top - 4), (px + tw + 3, top + 6), c, ap, 3, glow=False)

# ---- generic animated chart helpers ----
class Axes:
    def __init__(s, x0=150, x1=970, y0=330, y1=900, xmax=10, ymax=10):
        s.x0, s.x1, s.y0, s.y1, s.xmax, s.ymax = x0, x1, y0, y1, xmax, ymax
    def P(s, x, y): return (s.x0 + (s.x1 - s.x0) * x / s.xmax, s.y1 - (s.y1 - s.y0) * y / s.ymax)
    def draw(s, fr, t, t0, a=1):
        pa = eo(prog(t, t0, t0 + .8)) * a
        fr.line(s.P(0, 0), s.P(s.xmax * 1.03, 0), WHITE, .7 * a, 3, glow=False, p=pa)
        fr.line(s.P(0, 0), s.P(0, s.ymax * 1.03), WHITE, .7 * a, 3, glow=False, p=pa)
        fr.text(s.P(s.xmax * 1.03, -s.ymax * .05), "x", MATH_I(40), WHITE, pa * .8)
        fr.text(s.P(-s.xmax * .05, s.ymax * 1.02), "y", MATH_I(40), WHITE, pa * .8)
    def points(s, fr, t, t0, xs, ys, c=CY, a=1, stagger=.06):
        for i, (x, y) in enumerate(zip(xs, ys)):
            k = back(prog(t, t0 + i * stagger, t0 + i * stagger + .45)); fr.dot(s.P(x, y), 11 * k, c, cl(k) * a)

def run(scene, w=W, h=H):
    if len(sys.argv) >= 3 and sys.argv[1] == "preview":
        prefix = sys.argv[3] if len(sys.argv) > 3 else "preview"
        for ts in sys.argv[2].split(","): scene(float(ts)).save(f"{prefix}_{ts}.png"); print(f"{prefix}_{ts}.png")
        return
    if len(sys.argv) < 4 or sys.argv[1] != "render": sys.exit("usage: render DUR OUT.mp4 | preview T1,T2 PREFIX")
    dur, out = float(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    for i in range(n):
        p.stdin.write(scene(i / FPS).tobytes())
        if i % 300 == 0: print(f"frame {i}/{n}", flush=True)
    p.stdin.close(); p.wait(); print("wrote", out)
