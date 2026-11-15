"""Worked example: motion graphics for two Coefficient of Determination (R²) shorts.
Timings are synced to the shorts' captions.
  SCENE=short1 python r2_scenes.py render 30 mg1.mp4      (30 s single clip)
  SCENE=short2 python r2_scenes.py render 62.2 mg2.mp4    (60 s, 5 joined clips)
  SCENE=short2 python r2_scenes.py preview 2,19,57 prev
"""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import numpy as np
from mg_engine import *

XS = np.array([.6, 1.3, 2.0, 2.6, 3.3, 3.9, 4.6, 5.2, 5.9, 6.5, 7.2, 7.9, 8.6, 9.3])
YS = 1.5 + .62 * XS + np.array([.9, -.7, .4, 1.1, -1.0, .2, -.6, 1.2, -.3, .8, -1.1, .5, -.4, .7])
B1, B0 = np.polyfit(XS, YS, 1); YH = B0 + B1 * XS; YBAR = YS.mean()
R2 = 1 - ((YS - YH) ** 2).sum() / ((YS - YBAR) ** 2).sum()     # real value shown on the gauge
AX = Axes(); P = AX.P
F_SST = [R_("SST", c=PINK), O("="), R_("Σ"), R_("("), V("y"), Sb("i"), O("−"), V("y", bar=1), R_(")"), Sp("2")]
F_SSR = [R_("SSR", c=GREEN), O("="), R_("Σ"), R_("("), V("y", hat=1), Sb("i"), O("−"), V("y", bar=1), R_(")"), Sp("2")]
F_SSE = [R_("SSE", c=ORANGE), O("="), R_("Σ"), R_("("), V("y"), Sb("i"), O("−"), V("y", hat=1), Sb("i"), R_(")"), Sp("2")]

def plot(fr, t, axes, pts, mean=None, line=None, A=1.0):
    AX.draw(fr, t, axes, A); AX.points(fr, t, pts, XS, YS, CY, A)
    if mean is not None:
        pm = eio(prog(t, mean, mean + 1.0)); fr.dash(P(0, YBAR), P(10, YBAR), PURPLE, .9 * A, 3, p=pm, t0=t)
        formula(fr, [R_("mean", c=PURPLE), V("y", bar=1, c=PURPLE)], P(10, YBAR)[0] - 70, P(10, YBAR)[1] - 30, 36, 1, a=pm * A)
    if line is not None:
        pl = eio(prog(t, line, line + 1.4)); fr.line(P(0, B0), P(10, B0 + B1 * 10), CY, A, 6, p=pl)
        e = P(9.6, B0 + B1 * 9.6); fr.text((e[0] - 10, e[1] - 46), "best-fit line ŷ", UNI(32), CY, pl * A, anchor="rm")

def segs(fr, t, kind, t0, A=1.0, stagger=.12, width=5, hl=None):
    for i, x in enumerate(XS):
        p = eo(prog(t, t0 + i * stagger, t0 + i * stagger + .5))
        if p <= 0: continue
        a, b, c, off = {"sst": ((x, YBAR), (x, YS[i]), PINK, -9), "ssr": ((x, YBAR), (x, YH[i]), GREEN, 0), "sse": ((x, YH[i]), (x, YS[i]), ORANGE, 9)}[kind]
        pa, pb = P(*a), P(*b); fr.line((pa[0] + off, pa[1]), (pb[0] + off, pb[1]), c, A * (1 if hl in (None, i) else .25), width, p=p)

def header(fr, t, txt, c, a0, a1): fr.chip(W / 2, 172, txt, c, win(t, a0, a1, .45, .35))

def short1(t):
    fr = Frame(t)
    plot(fr, t, 0, .3, mean=1.2, line=7.1)
    segs(fr, t, "sst", 2.4, 1.0 if t < 7 else (.35 if t < 25.4 else 1.0))
    header(fr, t, "SUM OF SQUARES TOTAL  ·  SST", PINK, .2, 7.0)
    formula(fr, F_SST, W / 2, 272, 64, prog(t, 3.6, 5.6), a=win(t, 3.6, 7.0))
    header(fr, t, "BEST-FIT REGRESSION LINE", CY, 7.0, 13.2)
    if 10.1 < t < 16:
        for i, x in enumerate(XS):
            k = back(prog(t, 10.2 + i * .05, 10.6 + i * .05)) * win(t, 10.1, 16); fr.ring(P(x, YH[i]), 9 * k, CY, cl(k), 3)
        formula(fr, [R_("prediction "), V("y", hat=1), O("→"), R_(" mean "), V("y", bar=1)], W / 2, 272, 60, 1, a=win(t, 10.3, 13.2))
    segs(fr, t, "ssr", 13.3, 1.0, stagger=.1, width=7, hl=(7 if t > 25.4 else None))
    header(fr, t, "REGRESSION SUM OF SQUARES  ·  SSR", GREEN, 13.2, 30.5)
    formula(fr, F_SSR, W / 2, 272, 64, prog(t, 17.9, 19.6), a=win(t, 17.9, 22.5))
    ea = win(t, 22.5, 30.5)
    if ea > 0:
        fr.text((W / 2, 250), "EXPLAINED VARIATION", BLACK(44), GREEN, ea)
        fr.d.rounded_rectangle([240, 292, 840, 320], radius=14, fill=(255, 255, 255, int(30 * ea)))
        fr.bar(240, 292, 240 + max(600 * eio(prog(t, 23, 25.2)) * R2, 28), 320, GREEN, ea, 14)
    if t > 25.4:
        i = 7; k = elastic(prog(t, 25.5, 26.6)); pa, pb, pc = P(XS[i], YBAR), P(XS[i], YH[i]), P(XS[i], YS[i])
        fr.ring(pb, 34 * k, GREEN, cl(k), 4)
        fr.text((pb[0] + 60, (pa[1] + pb[1]) / 2), "SSR", BLACK(42), GREEN, cl(k), anchor="lm")
        fr.text((pc[0] - 60, (pa[1] + pc[1]) / 2 - 40), "SST", BLACK(42), PINK, cl(k), anchor="rm")
    return fr.render()

def short2(t):
    fr = Frame(t)
    if t < 15.7:   # kinetic title + definition
        a = win(t, 0, 15.5, .2, .5); c = (W / 2, 450)
        for j, (r, sp, col, ext) in enumerate([(185, 40, CY, 250), (160, -60, PURPLE, 200), (215, 25, PINK, 120)]):
            k = eo(prog(t, .1 + j * .15, 1.2 + j * .15)); fr.ring(c, r * k, col, a * k * .9, 4, start=t * sp + j * 60, ext=ext * k)
        k = elastic(prog(t, .3, 1.6)); fr.text(c, "R²", MATH_BI(190 * max(k, .01)), WHITE, a * cl(k))
        fr.kinetic_title(t, "COEFFICIENT OF DETERMINATION", W / 2, 150, 50, .2, a=a)
        for li, (ws, t0) in enumerate(zip([["AMOUNT", "OF", "VARIATION"], ["EXPLAINED", "BY", "THE"], ["INDEPENDENT", "VARIABLE"], ["IN", "THE", "MODEL"]], [4.0, 6.0, 8.6, 12.4])):
            fr.kinetic_words(t, ws, W / 2, 720 + li * 72, 52, t0, a, gold=("VARIATION", "EXPLAINED"))
        return fr.render()
    A = win(t, 15.6, 45.75, .4, .4)
    if A > 0:
        plot(fr, t, 15.6, 15.8, mean=16.2, line=16.4, A=A)
        segs(fr, t, "ssr", 17.0, A * (1 if t < 29.2 else .3), stagger=.08, width=7)
        header(fr, t, "REGRESSION SUM OF SQUARES  ·  SSR", GREEN, 16.3, 29.2)
        formula(fr, F_SSR, W / 2, 272, 64, prog(t, 18.0, 19.8), a=win(t, 18.0, 25.2))
        fr.text((W / 2, 272), "EXPLAINED VARIATION  ✓", BLACK(46), GREEN, win(t, 25.2, 29.2))
        segs(fr, t, "sst", 29.4, A * (1 if t < 34.6 else .3), stagger=.08)
        header(fr, t, "TOTAL SUM OF SQUARES  ·  SST", PINK, 29.2, 34.6)
        formula(fr, F_SST, W / 2, 272, 64, prog(t, 30.0, 31.8), a=win(t, 30.0, 34.6))
        segs(fr, t, "sse", 35.0, A, stagger=.1, width=7)
        header(fr, t, "RESIDUAL SUM OF SQUARES  ·  SSE", ORANGE, 34.6, 45.75)
        formula(fr, F_SSE, W / 2, 272, 64, prog(t, 35.4, 37.2), a=win(t, 35.4, 40.8))
        fr.text((W / 2, 272), "ERROR  =  UNEXPLAINED VARIATION", BLACK(42), ORANGE, win(t, 40.8, 45.75))
    A2 = win(t, 45.6, 51.2, .4, .4)
    if A2 > 0:
        fr.chip(W / 2, 172, "SST  −  SSE  =  SSR", WHITE, A2, 40); bx0, bx1 = 140, 940
        for (y, lab, col, frac, t0) in [(330, "SST", PINK, 1.0, 45.8), (520, "SSE", ORANGE, 1 - R2, 46.6), (710, "SSR", GREEN, R2, 48.2)]:
            p = eio(prog(t, t0, t0 + .9))
            x0, x1 = (bx1 - (bx1 - bx0) * frac * p, bx1) if lab == "SSE" else (bx0, bx0 + (bx1 - bx0) * frac * p)
            fr.bar(x0, y - 40, max(x1, x0 + 1), y + 40, col, A2 * cl(p * 3)); fr.text(((x0 + x1) / 2, y), lab, BLACK(48), WHITE, A2 * cl(p * 2))
        pc = eo(prog(t, 47.6, 48.3)); xc = bx0 + (bx1 - bx0) * R2
        fr.dash((xc, 270), (xc, 760), WHITE, A2 * pc, 3, p=pc, t0=t); fr.text((xc + 20, 420), "−", BLACK(80), ORANGE, A2 * pc, anchor="lm")
        fr.text((W / 2, 860), "TOTAL  −  ERROR  =  EXPLAINED", BLACK(40), GOLD, A2 * eo(prog(t, 48.8, 49.6)))
    A3 = win(t, 51.0, 62.6, .4, .3)
    if A3 > 0:
        fr.chip(W / 2, 172, "R²  =  EXPLAINED  ÷  TOTAL", GOLD, A3, 38)
        fp = prog(t, 51.3, 53.0); cx, cy = W / 2, 330
        fr.text((cx - 150, cy), "R²", MATH_BI(110), WHITE, A3 * eo(fp * 2)); fr.text((cx - 50, cy), "=", MATH_R(90), WHITE, A3 * eo(fp * 2 - .4))
        fr.text((cx + 110, cy - 58), "SSR", BLACK(64), GREEN, A3 * eo(fp * 2 - .7)); fr.line((cx + 20, cy), (cx + 200, cy), WHITE, A3, 5, p=eo(fp * 2 - .6))
        fr.text((cx + 110, cy + 58), "SST", BLACK(64), PINK, A3 * eo(fp * 2 - 1.0))
        gc, gr = (W / 2, 850), 250; ga = A3 * eo(prog(t, 53.2, 54.2))
        fr.ring(gc, gr, (60, 70, 120), ga, 26, start=180, ext=180)
        v = max(0, eio(prog(t, 55.8, 57.0)) if t < 57.2 else 1 - (1 - R2) * elastic(prog(t, 57.2, 58.6)))
        fr.ring(gc, gr, mix(PINK, GREEN, v), ga, 26, start=180, ext=180 * v + .01)
        ang = math.pi * (1 - v); fr.line(gc, (gc[0] + (gr - 95) * math.cos(ang), gc[1] - (gr - 95) * math.sin(ang)), WHITE, ga, 7); fr.dot(gc, 16, WHITE, ga)
        fr.text((gc[0] - gr, gc[1] + 50), "0", BLACK(54), PINK, ga); fr.text((gc[0] + gr, gc[1] + 50), "1", BLACK(54), GREEN, ga)
        fr.text((gc[0], gc[1] - 165), f"{int(round(v * 100))}%", BLACK(110), WHITE, ga * eo(prog(t, 55.8, 56.2)))
        fr.text((gc[0], gc[1] + 120), "OF VARIATION EXPLAINED", BLACK(36), GOLD, A3 * eo(prog(t, 58.3, 59.0)))
        fr.text((W / 2, 500), "always between  0  and  1", BOLD(40), WHITE, A3 * eo(prog(t, 55.9, 56.6)) * (1 - eio(prog(t, 58.2, 58.6))))
    return fr.render()

run(short2 if os.environ.get("SCENE") == "short2" else short1)
