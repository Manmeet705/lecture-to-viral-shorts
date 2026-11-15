"""Synthesize ORIGINAL royalty-free audio (no licence or attribution needed, safe for
YouTube/Instagram): lo-fi background music, a whoosh and a pop.
  make_audio_assets.py OUTDIR [--dur 66] [--bpm 92] [--seed 1]
Writes music.wav, whoosh.wav, pop.wav (48 kHz stereo). Change --seed / --bpm for variety.
"""
import argparse, os, wave
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("outdir"); ap.add_argument("--dur", type=float, default=66)
ap.add_argument("--bpm", type=float, default=92); ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args(); os.makedirs(a.outdir, exist_ok=True); SR = 48000
def save(fn, x):
    x = (np.clip(x, -1, 1) * 32767).astype(np.int16); x = np.stack([x, x], 1) if x.ndim == 1 else x
    w = wave.open(os.path.join(a.outdir, fn), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close()
def lp(x, k):
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += k * (x[i] - s); y[i] = s
    return y
rng = np.random.default_rng(a.seed); beat = 60 / a.bpm; N = int(a.dur * SR); out = np.zeros(N)
n2f = lambda n: 440 * 2 ** ((n - 69) / 12)
progs = [[[57,60,64,69],[53,57,60,65],[48,52,55,60],[55,59,62,67]], [[50,53,57,62],[55,58,62,67],[48,52,55,60],[53,57,60,65]]]
chords = progs[a.seed % 2]; bar = 4 * beat
for b in range(int(a.dur / bar) + 1):
    c = chords[b % 4]; s = int(b * bar * SR)
    if s >= N: break
    L = min(int(bar * SR), N - s); tt = np.arange(L) / SR
    env = np.minimum(tt / .6, 1) * np.minimum((bar - tt) / .5, 1)
    out[s:s+L] += .05 * env * sum(np.sin(2*np.pi*n2f(n)*tt + .3*np.sin(2*np.pi*.3*tt)) + .3*np.sin(4*np.pi*n2f(n)*tt) for n in c)
    out[s:s+L] += .16 * np.sin(2*np.pi*n2f(c[0]-12)*tt) * np.exp(-tt*1.2)
    for k in range(8):
        ps = s + int(k*beat/2*SR); pl = int(.4*SR)
        if ps + pl > N: break
        pt = np.arange(pl) / SR; out[ps:ps+pl] += .045*np.sin(2*np.pi*n2f(c[[0,2,1,3,2,1,3,2][k]]+12)*pt)*np.exp(-pt*7)
for i in range(int(a.dur / beat)):
    s = int(i * beat * SR)
    if i % 2 == 0:
        L = int(.35*SR); tt = np.arange(L)/SR
        if s + L < N: out[s:s+L] += .35*np.sin(2*np.pi*(50+90*np.exp(-tt*25))*tt)*np.exp(-tt*9)
    else:
        L = int(.2*SR); tt = np.arange(L)/SR
        if s + L < N: out[s:s+L] += .08*rng.standard_normal(L)*np.exp(-tt*18)
    for h in (0, .5):
        hs = s + int(h*beat*SR); L = int(.05*SR)
        if hs + L < N:
            nz = rng.standard_normal(L); nz = nz - lp(nz, .3); out[hs:hs+L] += .03*nz*np.exp(-np.arange(L)/SR*80)
out = lp(out, .35) + .004 * lp(rng.standard_normal(N), .1); out /= np.max(np.abs(out)) * 1.1
save("music.wav", out)
L = int(.7*SR); tt = np.arange(L)/SR; nz = rng.standard_normal(L); k = .02 + .5*np.sin(np.pi*tt/.7)**2
y = np.empty(L); s_ = 0.0
for i in range(L): s_ += k[i]*(nz[i]-s_); y[i] = s_
y *= np.sin(np.pi*tt/.7)**1.5; save("whoosh.wav", .8*y/np.max(np.abs(y)))
L = int(.12*SR); tt = np.arange(L)/SR; save("pop.wav", .6*np.sin(2*np.pi*(900-500*tt/.12)*tt)*np.exp(-tt*40))
print("music.wav whoosh.wav pop.wav written to", a.outdir)
