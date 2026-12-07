"""Synthesised promo bed (ldnddev-owned, no third-party samples): 120 BPM, I-V-vi-IV in C.
Usage: python make_music.py <out.wav> <duration_s> <cta_s> [drop_s]
(drop_s: before it only pad, hats and a soft pulse play; the full groove drops in on the beat at drop_s)
Four-on-the-floor kick, offbeat hats, claps on 2/4, pumping bass, plucked arps, soft pad.
Light intro (bar 1), full groove, a short lift into the CTA bar, final chord rings out."""
import sys, numpy as np, wave
SR = 48000; BPM = 120; B = 60 / BPM
out, DUR, CTA = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
DROP = float(sys.argv[4]) if len(sys.argv) > 4 else None
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
t_ = lambda d: np.arange(int(d * SR)) / SR
def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N or j <= i: return
    s = sig[: j - i] * g
    L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))
def lp(x, a):  # one-pole low-pass
    from scipy.signal import lfilter; return lfilter([a], [1, a - 1], x)
def hp(x, a): return x - lp(x, a)
def kick():
    t = t_(0.32); f = 45 + 95 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def clap():
    t = t_(0.18); n = rng.standard_normal(len(t))
    return hp(n, 0.25) * np.exp(-t * 22) * 0.5
def hat(open_=False):
    t = t_(0.12 if open_ else 0.05); n = rng.standard_normal(len(t))
    return hp(hp(n, 0.6), 0.6) * np.exp(-t * (30 if open_ else 80)) * 0.25
def note(f, d, harm=(1, .5, .25), dec=6.0):
    t = t_(d); s = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in zip((1, 2, 3), harm))
    return s * np.exp(-t * dec) * np.minimum(1, t * 200)
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [57, 60, 64, 69]), (41, [57, 60, 65, 69])]  # C G Am F
KICK, CLAP, HAT, PLK = kick(), clap(), hat(), None
bars = int(np.ceil(DUR / (4 * B)))
cta_bar = int(round(CTA / (4 * B)))
for bar in range(bars):
    t0 = bar * 4 * B; root, chord = CH[bar % 4]
    end = bar >= cta_bar + 1
    if end:
        break
    intro = bar == 0 and DROP is None
    lift = bar == cta_bar - 1
    pre = lambda tt: DROP is not None and tt < DROP - 1e-6   # before the drop: sparse
    for b in range(4):
        tb = t0 + b * B
        if pre(tb):
            add(hat(), tb + B / 2, pan=-0.3, g=0.7)
            if b == 0: add(lp(KICK, 0.05), tb, g=0.35)   # soft muffled pulse on the bar
            continue
        if DROP is not None and abs(tb - DROP) < 1e-6: add(CLAP, tb, g=0.7); add(hat(True), tb, pan=0.3, g=0.7)
        if not intro or b >= 2: add(KICK, tb, g=0.9)
        if b in (1, 3) and not intro: add(CLAP, tb, pan=0.1, g=0.8)
        add(hat(), tb + B / 2, pan=-0.3, g=0.9)
        if lift and b >= 2: add(hat(True), tb + B / 4, pan=0.3, g=0.6); add(hat(True), tb + 3 * B / 4, pan=-0.3, g=0.6)
        # pumping bass on the offbeat 8th
        add(lp(note(mid(root), B / 2, (1, .6, .3), 7), 0.08), tb + B / 2, g=0.55)
    # plucked arp (16ths) and a soft pad
    arp = [chord[i % 4] + (12 if (i // 4) % 2 else 0) for i in range(16)]
    for i, m in enumerate(arp):
        if pre(t0 + i * B / 4): continue
        if intro and i < 8: continue
        add(note(mid(m), 0.35, (1, .3, .1), 10), t0 + i * B / 4, pan=0.35 if i % 2 else -0.35, g=0.11)
    pad = sum(note(mid(m) * d, 4 * B, (1, .2, 0), 0.4) for m in chord[:3] for d in (1, 1.003))
    pad *= np.minimum(1, t_(4 * B) * 3)
    add(lp(pad, 0.05), t0, g=0.06)
# final hit on the CTA bar: kick, clap and a ringing C chord
t0 = (cta_bar + 1) * 4 * B
add(KICK, t0, g=0.9)
ring = sum(note(mid(m), DUR - t0, (1, .3, .1), 0.9) for m in (48, 60, 64, 67, 72))
add(lp(ring, 0.1), t0, g=0.12)
mix = np.stack([L, R], 1)
fade = int(0.6 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= np.max(np.abs(mix)) / 0.8
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print(f'{out}: {DUR}s, {BPM} BPM, bars={bars}, cta_bar={cta_bar}, final hit at {t0:.2f}s')
