#!/usr/bin/env python3
"""sfxlib.py: builds the Cinematic Editor's own sound-effects library (140+ sounds) and its catalog.

Every sound is designed here from layers (sub, body, transient, air, stereo tail), so the library is owned outright
and can ship with the skill and be reused in every video. Each entry in the catalog says what it is FOR, where its
sync point is, how loud/bright/long it is and when NOT to use it; sounddesign.py chooses from it.

  python3 sfxlib.py build [--out ../assets/sfx]        # (re)generate the WAVs + catalog.json
  python3 sfxlib.py list [--role transition]           # browse
  python3 sfxlib.py import FOLDER                       # add your own licensed packs (auto-tagged from names + audio)

Sync anchor per sound: 'peak' = loudest moment goes ON the visual event (whooshes peak on the cut);
'onset' = attack goes 1 frame AFTER the picture (hits, pops, clicks); 'end' = finishes 1 frame BEFORE (risers).
"""
import argparse, json, math, re, sys
from pathlib import Path
import numpy as np

SR = 48000
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "sfx"


# ------------------------------------------------------------------ DSP building blocks
def sos_filter(x, kind, f, order=4):
    from scipy.signal import butter, sosfilt
    f = np.clip(np.atleast_1d(f), 20, SR / 2 - 100)
    sos = butter(order, f if len(f) > 1 else f[0], btype=kind, fs=SR, output="sos")
    return sosfilt(sos, x)


def sweep_filter(x, f0, f1, curve=None, kind="lowpass", steps=48):
    """Time-varying filter: process in overlapping blocks with interpolated cutoff (a 'moving' whoosh)."""
    n = len(x); out = np.zeros(n); win = np.hanning(2 * (n // steps) + 2)
    hop = n // steps or 1
    for k in range(steps + 1):
        a = max(0, k * hop - hop); b = min(n, k * hop + hop)
        if b <= a: continue
        u = (k / steps) if curve is None else curve(k / steps)
        fc = f0 * (f1 / f0) ** u if f0 > 0 and f1 > 0 else f0 + (f1 - f0) * u
        seg = sos_filter(x[max(0, a - 512):b], kind, fc, 2)[a - max(0, a - 512):]
        w = np.hanning(len(seg) + 2)[1:-1]
        out[a:b] += seg * w
    return out


def env_adsr(n, a, d, s, r, sustain_len=None):
    a_, d_, r_ = int(a * SR), int(d * SR), int(r * SR); s_len = max(0, n - a_ - d_ - r_)
    return np.concatenate([np.linspace(0, 1, max(1, a_)), np.linspace(1, s, max(1, d_)), np.full(s_len, s), np.linspace(s, 0, max(1, r_))])[:n]


def exp_env(n, a, t):
    tt = np.arange(n) / SR; return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-np.maximum(0, tt - a) / max(t, 1e-4))


def gauss_env(n, peak, width):
    tt = np.arange(n) / SR; return np.exp(-((tt - peak) / width) ** 2)


def sine_sweep(n, f0, f1, curve="exp"):
    t = np.arange(n) / SR; T = n / SR
    f = f0 * (f1 / f0) ** (t / T) if curve == "exp" else f0 + (f1 - f0) * t / T
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def noise(n, rng, color="white"):
    x = rng.standard_normal(n)
    if color == "pink": x = sos_filter(x, "lowpass", 4000, 1) * 0.6 + sos_filter(x, "lowpass", 600, 1) * 0.6
    if color == "brown": x = np.cumsum(x); x = x - sos_filter(x, "lowpass", 20, 1); x /= np.abs(x).max() + 1e-9
    return x


def reverb(x, rng, size=0.6, mix=0.25, bright=6000):
    n = int(size * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / (size / 4))
    ir = sos_filter(ir, "lowpass", bright, 2); ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    from scipy.signal import fftconvolve
    wet = fftconvolve(x, ir)[: len(x) + n // 2]
    dry = np.pad(x, (0, len(wet) - len(x)))
    return dry * (1 - mix) + wet * mix


def stereo(x, rng, width=0.3, pan=None):
    """Decorrelated stereo; pan = (start, end) in -1..1 for movement (doppler-style whooshes)."""
    d = int(SR * 0.00035 * width * 10)
    l, r = x.copy(), np.concatenate([np.zeros(d), x[: len(x) - d]]) if d else x.copy()
    if pan:
        p = np.linspace(pan[0], pan[1], len(x)); gl, gr = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
        l, r = l * gl * 1.41, r * gr * 1.41
    return np.stack([l, r], 1)


def norm(x, peak_db=-1.0):
    return x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)


def fm_bell(n, f, ratio=3.5, index=4.0, decay=0.8):
    t = np.arange(n) / SR; mod = index * np.exp(-t / (decay * 0.6)) * np.sin(2 * np.pi * f * ratio * t)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t / decay)


# ------------------------------------------------------------------ sound designs (each returns (stereo, sync_seconds))
def whoosh(rng, dur=0.55, peak=0.62, lo=300, hi=7000, body=True, deep=False, bright=False, pan=(-0.7, 0.7)):
    n = int(dur * SR); pk = dur * peak
    x = noise(n, rng, "pink")
    curve = lambda u: np.exp(-((u - peak) / 0.22) ** 2)
    x = sweep_filter(x, lo, hi * (1.4 if bright else 1), curve=lambda u: 0.15 + 0.85 * curve(u), kind="lowpass")
    x = sos_filter(x, "highpass", 120 if not deep else 50, 2)
    e = gauss_env(n, pk, dur * 0.22) ** 1.2
    y = x * e
    if body:   # pitched air body that sweeps through (sells the speed)
        y += 0.25 * sine_sweep(n, 180 if not deep else 70, 520 if not deep else 160) * gauss_env(n, pk, dur * 0.15)
    if deep: y += 0.5 * sine_sweep(n, 55, 38) * gauss_env(n, pk, dur * 0.2)
    return norm(stereo(y, rng, 0.4, pan)), pk


def swish(rng, dur=0.22, hi=9000):
    n = int(dur * SR); x = noise(n, rng)
    x = sweep_filter(x, 1500, hi, kind="bandpass" if False else "lowpass"); x = sos_filter(x, "highpass", 900, 2)
    pk = dur * 0.45; return norm(stereo(x * gauss_env(n, pk, dur * 0.18), rng, 0.6, (-0.4, 0.4))), pk


def reverse_whoosh(rng, dur=1.0):
    y, pk = whoosh(rng, dur, peak=0.5); y = y[::-1] * np.linspace(0, 1, len(y))[:, None] ** 2
    return norm(y), dur * 0.97


def impact(rng, kind="cinematic", dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(48 + 60 * np.exp(-t * 18)) / SR) * exp_env(n, 0.002, 0.45 if kind != "punch" else 0.2)
    trans = sos_filter(noise(n, rng), "bandpass", [800, 6000], 2) * exp_env(n, 0.0005, 0.012)
    body = sos_filter(noise(n, rng, "pink"), "lowpass", 900, 2) * exp_env(n, 0.001, 0.09)
    if kind == "cinematic": y = 1.0 * sub + 0.6 * trans + 0.7 * body; y = reverb(y, rng, 1.6, 0.3, 3500)
    elif kind == "punch": y = 0.9 * sub + 0.9 * trans + 0.5 * body
    elif kind == "soft": y = 0.7 * sub + 0.15 * trans + 0.4 * sos_filter(body, "lowpass", 400, 2)
    elif kind == "metal":
        ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in [(523, .5), (1187, .35), (2210, .22), (3301, .15)])
        y = 0.4 * sub + 0.6 * trans + 0.5 * ring; y = reverb(y, rng, 1.2, 0.25, 7000)
    elif kind == "boom":
        y = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t * 6)) / SR) * exp_env(n, 0.004, 0.9) + 0.25 * trans
    else: y = sub + trans
    return norm(stereo(y[:n] if len(y.shape) == 1 else y, rng, 0.2)), 0.0


def sub_drop(rng, dur=1.4, f0=90, f1=28):
    n = int(dur * SR); y = sine_sweep(n, f0, f1) * exp_env(n, 0.003, dur * 0.45)
    y = np.tanh(y * 1.6) * 0.9
    return norm(stereo(y, rng, 0.05)), 0.0


def boom808(rng, f=45, dur=1.2, drive=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * np.cumsum(f + f * 2.2 * np.exp(-t * 35)) / SR) * exp_env(n, 0.002, dur * 0.4)
    y = np.tanh(y * drive) + 0.2 * sos_filter(noise(n, rng), "highpass", 3000, 2) * exp_env(n, 0.0003, 0.004)
    return norm(stereo(y, rng, 0.05)), 0.0


def riser(rng, dur=2.0, kind="noise"):
    n = int(dur * SR); u = np.linspace(0, 1, n)
    if kind == "noise":
        y = sweep_filter(noise(n, rng), 300, 9000, kind="lowpass") * u ** 2.2
    elif kind == "tonal":
        y = (sine_sweep(n, 110, 880) + 0.5 * sine_sweep(n, 165, 1320)) * u ** 2 + 0.3 * sweep_filter(noise(n, rng), 400, 6000) * u ** 3
    elif kind == "shepard":
        y = np.zeros(n)
        for k in range(6):
            f0 = 55 * 2 ** k; ph = sine_sweep(n, f0, f0 * 2); w = np.sin(np.pi * ((k + u) / 6)) ** 2; y += ph * w
        y *= u ** 1.5
    else:   # "suck": reversed reverb swell
        y, _ = impact(rng, "cinematic", dur); y = y[::-1, 0] * u
    y = reverb(y, rng, 0.8, 0.2)[:n]
    return norm(stereo(y, rng, 0.5)), dur


def downer(rng, dur=0.9, kind="tapestop"):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "tapestop":
        f = 220 * (1 - t / dur) ** 2 + 20; y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 * (1 - t / dur)
        y = sos_filter(y, "lowpass", 2500, 2)
    else:   # power down
        y = sine_sweep(n, 800, 40) * (1 - t / dur) ** 1.5 + 0.2 * sweep_filter(noise(n, rng), 6000, 200) * (1 - t / dur)
    return norm(stereo(y, rng, 0.2)), 0.0


def pop(rng, f=600, dur=0.12, kind="bubble"):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "bubble": fr = f * (1 + 1.4 * np.exp(-t * 60))
    elif kind == "mouth": fr = f * (1 - 0.5 * (1 - np.exp(-t * 40)))
    else: fr = f * (1 + 0.3 * np.exp(-t * 90))
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * exp_env(n, 0.001, dur * 0.25)
    y += 0.25 * sos_filter(noise(n, rng), "highpass", 2000, 2) * exp_env(n, 0.0002, 0.003)
    return norm(stereo(y, rng, 0.15)), 0.0


def click(rng, kind="ui", dur=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "ui": y = np.sin(2 * np.pi * 2400 * t) * exp_env(n, 0.0002, 0.006) + 0.5 * sos_filter(noise(n, rng), "highpass", 4000, 2) * exp_env(n, 0.0001, 0.002)
    elif kind == "mouse": y = sos_filter(noise(n, rng), "bandpass", [1800, 6000], 2) * exp_env(n, 0.0001, 0.004); y[int(0.03 * SR):] += 0.5 * y[: n - int(0.03 * SR)] * 0.6
    elif kind == "wood": y = (np.sin(2 * np.pi * 900 * t) + 0.5 * np.sin(2 * np.pi * 1730 * t)) * exp_env(n, 0.0003, 0.02)
    elif kind == "tick": y = np.sin(2 * np.pi * 3600 * t) * exp_env(n, 0.0001, 0.003)
    else: y = sos_filter(noise(n, rng), "highpass", 3000, 2) * exp_env(n, 0.0001, 0.003)
    return norm(stereo(y, rng, 0.1)), 0.0


def ding(rng, f=1320, kind="bell", dur=1.4):
    n = int(dur * SR)
    if kind == "bell": y = fm_bell(n, f, 3.5, 3.0, 0.7)
    elif kind == "success": y = fm_bell(n, f, 2.0, 1.5, 0.5); m = int(0.09 * SR); y[m:] += 0.8 * fm_bell(n - m, f * 1.5, 2.0, 1.5, 0.6)
    elif kind == "notify": y = fm_bell(n, f, 1.0, 0.8, 0.25); m = int(0.12 * SR); y[m:] += fm_bell(n - m, f * 1.26, 1.0, 0.8, 0.35)
    elif kind == "cash":
        y = fm_bell(n, 2093, 2.76, 2.5, 0.5) + 0.7 * fm_bell(n, 2637, 2.76, 2.5, 0.45)
        k = int(0.05 * SR); drawer = sos_filter(noise(k * 6, rng), "bandpass", [300, 2500], 2) * exp_env(k * 6, 0.001, 0.05)
        y[:len(drawer)] += 0.6 * drawer
    else: y = fm_bell(n, f, 1.4, 2.0, 0.9)
    return norm(stereo(reverb(y, rng, 0.9, 0.2)[:n], rng, 0.5)), 0.0


def glitch(rng, dur=0.35, kind="stutter"):
    n = int(dur * SR); y = np.zeros(n); pos = 0
    while pos < n:
        ln = int(rng.uniform(0.008, 0.045) * SR)
        if kind == "stutter": seg = np.sign(np.sin(2 * np.pi * rng.uniform(80, 1200) * np.arange(ln) / SR)) * rng.uniform(0.3, 1)
        elif kind == "data": seg = np.round(rng.standard_normal(ln) * 3) / 3 * rng.uniform(0.2, 1)
        else: seg = rng.standard_normal(ln) * (rng.random() > 0.3)
        y[pos:pos + ln] = seg[: n - pos]; pos += ln + int(rng.uniform(0, 0.02) * SR)
    y = sos_filter(y, "highpass", 150, 2) * env_adsr(n, 0.002, 0.05, 0.8, 0.05)
    return norm(stereo(y, rng, 0.8)), 0.0


def typing(rng, dur=1.6, rate=11):
    n = int(dur * SR); y = np.zeros(n); t = 0.0
    while t < dur - 0.05:
        k, _ = click(rng, rng.choice(["mouse", "wood", "ui"]), 0.05); i = int(t * SR); m = min(len(k), n - i)
        y[i:i + m] += k[:m, 0] * rng.uniform(0.5, 1.0); t += rng.exponential(1 / rate) + 0.03
    return norm(stereo(y, rng, 0.2)), 0.0


def shutter(rng, kind="dslr"):
    n = int(0.25 * SR)
    a, _ = click(rng, "mouse", 0.25); b, _ = click(rng, "wood", 0.25)
    y = a[:, 0] * 0.9; d = int((0.06 if kind == "dslr" else 0.03) * SR); y[d:] += b[: n - d, 0] * 0.8
    y += 0.3 * sos_filter(noise(n, rng), "bandpass", [2000, 8000], 2) * exp_env(n, 0.0005, 0.02)
    return norm(stereo(y, rng, 0.2)), 0.0


def stamp(rng, kind="rubber"):
    n = int(0.5 * SR); t = np.arange(n) / SR
    thud = sos_filter(noise(n, rng, "pink"), "lowpass", 500 if kind == "rubber" else 900, 2) * exp_env(n, 0.001, 0.05)
    knock = np.sin(2 * np.pi * (140 if kind == "rubber" else 220) * t) * exp_env(n, 0.001, 0.06)
    y = thud + 0.8 * knock + 0.3 * sos_filter(noise(n, rng), "highpass", 2500, 2) * exp_env(n, 0.0003, 0.004)
    return norm(stereo(y, rng, 0.1)), 0.0


def swell(rng, dur=2.5, f=220, kind="pad"):
    n = int(dur * SR); t = np.arange(n) / SR
    chord = sum(np.sin(2 * np.pi * f * m * t + rng.uniform(0, 6)) for m in (1, 1.26, 1.5, 2))
    air = sos_filter(noise(n, rng), "bandpass", [2000, 9000], 2) * 0.3
    y = (chord * 0.3 + (air if kind == "air" else 0)) * np.sin(np.pi * t / dur) ** 2
    return norm(stereo(reverb(y, rng, 1.5, 0.35)[:n], rng, 0.9)), dur / 2


def zap(rng, dur=0.3, f0=3000, f1=200):
    n = int(dur * SR); y = sine_sweep(n, f0, f1) * exp_env(n, 0.001, dur * 0.3) + 0.3 * np.sign(sine_sweep(n, f0 / 2, f1 / 2)) * exp_env(n, 0.001, dur * 0.15)
    return norm(stereo(y, rng, 0.3, (0.6, -0.6))), 0.0


def boing(rng, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; f = 180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4)
    return norm(stereo(np.sin(2 * np.pi * np.cumsum(f) / SR) * exp_env(n, 0.002, 0.25), rng, 0.1)), 0.0


def sparkle(rng, dur=1.2):
    n = int(dur * SR); y = np.zeros(n)
    for k in range(14):
        i = int(rng.uniform(0, 0.6) * SR); f = rng.uniform(2500, 6500); m = n - i
        y[i:] += fm_bell(m, f, 1.0, 0.5, 0.18) * rng.uniform(0.3, 1)
    return norm(stereo(y, rng, 1.0)), 0.0


def heartbeat(rng, bpm=70):
    n = int(1.8 * SR); y = np.zeros(n); beat = 60 / bpm
    for t0, g in ((0.0, 1.0), (0.18, 0.7), (beat, 1.0), (beat + 0.18, 0.7)):
        k, _ = impact(rng, "soft", 0.4); i = int(t0 * SR); m = min(len(k), n - i); y[i:i + m] += k[:m, 0] * g
    return norm(stereo(sos_filter(y, "lowpass", 300, 2), rng, 0.05)), 0.0


def scratch(rng, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; base = noise(int(dur * SR * 3), rng, "pink")
    speed = 1 + 1.8 * np.sin(2 * np.pi * 3.5 * t); pos = np.clip(np.cumsum(speed), 0, len(base) - 1).astype(int)
    y = sos_filter(base[pos], "bandpass", [300, 3000], 2) * np.abs(speed) * env_adsr(n, 0.005, 0.05, 0.9, 0.08)
    return norm(stereo(y, rng, 0.3)), 0.0


# ------------------------------------------------------------------ the library: role, design, metadata
def recipes():
    R = []
    def add(cat, name, fn, kw, role, uses, avoid, energy, seed=0):
        R.append(dict(cat=cat, name=name, fn=fn, kw=kw, role=role, uses=uses, avoid=avoid, energy=energy, seed=seed))
    # transitions
    for i, (d, lo, hi, deep, bright) in enumerate([(0.35, 500, 8000, 0, 1), (0.45, 400, 7000, 0, 0), (0.55, 300, 6500, 0, 0), (0.7, 250, 5500, 0, 0), (0.9, 180, 4500, 1, 0),
                                                  (0.4, 600, 9500, 0, 1), (0.6, 200, 5000, 1, 0), (1.1, 150, 4000, 1, 0), (0.5, 350, 7500, 0, 1), (0.3, 700, 10000, 0, 1),
                                                  (0.8, 220, 6000, 0, 0), (0.65, 300, 6800, 1, 1)]):
        spd = "fast" if d < 0.5 else "medium" if d < 0.8 else "slow"
        add("whoosh", f"whoosh_{spd}_{i:02d}", whoosh, dict(dur=d, lo=lo, hi=hi, deep=bool(deep), bright=bool(bright), pan=(-0.8, 0.8) if i % 2 else (0.8, -0.8)),
            "transition", ["whip pan", "scene change", "zoom transition", "b-roll in", "fast camera move", "graphic flying in"],
            "talking-head jump cuts within one take; calm/emotional moments; every cut (habituation)", 3 if spd == "fast" else 2 if spd == "medium" else 2, i)
    for i, d in enumerate([0.16, 0.2, 0.24, 0.28, 0.32, 0.18, 0.22, 0.26]):
        add("swish", f"swish_{i:02d}", swish, dict(dur=d, hi=8000 + 500 * i), "micro-motion", ["text slide", "card slide", "small camera move", "hand gesture", "page turn"],
            "big scene changes (too small); under important words", 1, 100 + i)
    for i, d in enumerate([0.6, 0.8, 1.0, 1.3]):
        add("reverse", f"reverse_whoosh_{i:02d}", reverse_whoosh, dict(dur=d), "pre-cut suck", ["into a hard cut", "into a reveal", "sucked into the next scene"],
            "if a riser already leads in", 2, 200 + i)
    # hits
    for i, (k, d) in enumerate([("cinematic", 1.6), ("cinematic", 2.2), ("punch", 0.8), ("punch", 0.6), ("soft", 0.7), ("soft", 0.9), ("metal", 1.4), ("boom", 2.0),
                                ("cinematic", 1.2), ("punch", 0.7), ("boom", 1.6), ("metal", 1.0)]):
        add("impact", f"impact_{k}_{i:02d}", impact, dict(kind=k, dur=d), "emphasis hit",
            ["payoff word", "reveal", "title slam", "logo land", "beat drop", "smash cut"] if k != "soft" else ["card landing", "text land", "gentle emphasis"],
            "more than 1 per 8-10 s; under emotional confessions; without a visual event", 5 if k in ("cinematic", "boom") else 3, 300 + i)
    for i, (f0, f1, d) in enumerate([(90, 28, 1.4), (120, 30, 1.8), (70, 25, 1.2), (150, 35, 2.2), (100, 32, 1.0), (80, 22, 1.6)]):
        add("subdrop", f"sub_drop_{i:02d}", sub_drop, dict(f0=f0, f1=f1, dur=d), "weight", ["drop after a riser", "big reveal", "transition into a new section"],
            "phone-speaker-only mixes rely on harmonics: pair with a transient", 4, 400 + i)
    for i, (f, d, drv) in enumerate([(45, 1.2, 2.2), (40, 1.6, 3.0), (52, 0.9, 1.8), (36, 2.0, 2.6), (48, 1.0, 4.0), (58, 0.8, 2.0)]):
        add("boom", f"boom808_{i:02d}", boom808, dict(f=f, dur=d, drive=drv), "meme/hype boom", ["punchline", "bold claim", "fast-cut hype moment", "beat drop"],
            "luxury, emotional, educational authority pieces", 4, 500 + i)
    # builds and releases
    for i, (d, k) in enumerate([(1.0, "noise"), (1.6, "noise"), (2.5, "noise"), (1.5, "tonal"), (2.5, "tonal"), (3.0, "shepard"), (2.0, "shepard"), (1.2, "suck"),
                                (0.6, "noise"), (4.0, "tonal")]):
        add("riser", f"riser_{k}_{i:02d}", riser, dict(dur=d, kind=k), "build tension", ["into the payoff", "before a reveal", "before a drop", "countdown"],
            "smash cuts (telegraphs the surprise); more than 1 per 15-20 s", 3, 600 + i)
    for i, (d, k) in enumerate([(0.9, "tapestop"), (1.3, "tapestop"), (0.7, "powerdown"), (1.2, "powerdown"), (0.5, "tapestop")]):
        add("downer", f"{k}_{i:02d}", downer, dict(dur=d, kind=k), "stop / fail", ["record-stop moment", "plot twist", "something going wrong", "freeze frame"],
            "positive/luxury moments", 3, 700 + i)
    # UI and graphics
    for i, (f, d, k) in enumerate([(500, .12, "bubble"), (650, .1, "bubble"), (800, .09, "bubble"), (420, .14, "mouth"), (560, .12, "mouth"), (900, .08, "bright"),
                                   (1100, .07, "bright"), (380, .16, "bubble"), (720, .1, "mouth"), (1300, .06, "bright"), (600, .11, "bubble"), (480, .13, "mouth")]):
        add("pop", f"pop_{k}_{i:02d}", pop, dict(f=f, dur=d, kind=k), "element appears", ["caption/keyword lands", "product card pops", "emoji/sticker", "bullet point", "counter tick"],
            "every word of full captions; luxury pieces (use soft clicks instead)", 1, 800 + i)
    for i, k in enumerate(["ui", "ui", "mouse", "mouse", "wood", "wood", "tick", "tick", "air", "ui"]):
        add("click", f"click_{k}_{i:02d}", click, dict(kind=k), "precise UI event", ["button press", "cursor click", "selection", "toggle", "timer tick", "subtle text in"],
            "large reveals (too small)", 1, 900 + i)
    for i, (f, k) in enumerate([(1320, "bell"), (1760, "bell"), (880, "success"), (1047, "success"), (1568, "notify"), (1175, "notify"), (0, "cash"), (0, "cash"), (660, "chime"), (990, "chime")]):
        add("ding", f"ding_{k}_{i:02d}", ding, dict(f=f or 1000, kind=k), "positive signal",
            ["price / money / sale" if k == "cash" else "correct / success / new idea", "notification", "checkmark"], "sad or serious moments; repeated more than twice", 2, 1000 + i)
    for i, (d, k) in enumerate([(0.3, "stutter"), (0.45, "stutter"), (0.25, "data"), (0.4, "data"), (0.35, "static"), (0.6, "static"), (0.2, "stutter"), (0.5, "data")]):
        add("glitch", f"glitch_{k}_{i:02d}", glitch, dict(dur=d, kind=k), "digital disruption", ["glitch transition", "tech/AI topic", "error / fake-out", "data on screen"],
            "luxury, emotional, nature", 3, 1100 + i)
    for i, (d, r) in enumerate([(1.2, 10), (2.0, 12), (0.8, 14), (3.0, 9)]):
        add("typing", f"typing_{i:02d}", typing, dict(dur=d, rate=r), "typing", ["search bar typing", "text typed on screen", "DM/chat mockup"], "anything not typed", 1, 1200 + i)
    for i, k in enumerate(["dslr", "dslr", "phone", "phone"]):
        add("shutter", f"shutter_{k}_{i:02d}", shutter, dict(kind=k), "camera", ["photo flash", "freeze frame", "screenshot", "polaroid moment"], "no photo/flash on screen", 2, 1300 + i)
    for i, k in enumerate(["rubber", "rubber", "box", "box"]):
        add("stamp", f"stamp_{k}_{i:02d}", stamp, dict(kind=k), "stamp / place", ["FREE / SOLD / APPROVED stamp", "label slap", "object placed on table"], "floating/soft animations", 2, 1400 + i)
    for i, (d, f, k) in enumerate([(2.5, 220, "pad"), (3.5, 196, "air"), (2.0, 262, "air"), (4.0, 147, "pad"), (3.0, 330, "air"), (2.2, 175, "pad")]):
        add("swell", f"swell_{k}_{i:02d}", swell, dict(dur=d, f=f, kind=k), "emotional lift", ["reveal of a beautiful shot", "inspiring line", "slow push-in", "luxury product reveal"],
            "hype edits; under fast talking", 2, 1500 + i)
    for i, (d, f0, f1) in enumerate([(0.25, 3000, 200), (0.35, 4000, 300), (0.2, 2500, 400), (0.4, 200, 3000)]):
        add("zap", f"zap_{i:02d}", zap, dict(dur=d, f0=f0, f1=f1), "energy zap", ["fast graphic flying out", "teleport/transform", "gaming/tech"], "serious content", 3, 1600 + i)
    for i in range(3): add("boing", f"boing_{i:02d}", boing, dict(dur=0.5 + 0.1 * i), "comedy", ["comedic bounce", "fail", "playful reaction"], "anything serious or premium", 2, 1700 + i)
    for i in range(4): add("sparkle", f"sparkle_{i:02d}", sparkle, dict(dur=1.0 + 0.2 * i), "magic / shine", ["product shine", "new / clean", "transformation", "glow-up"], "gritty/serious", 2, 1800 + i)
    for i, b in enumerate([60, 72, 90]): add("heartbeat", f"heartbeat_{b}", heartbeat, dict(bpm=b), "tension body", ["suspense", "nervous moment", "countdown to reveal"], "upbeat content", 3, 1900 + i)
    for i in range(3): add("scratch", f"scratch_{i:02d}", scratch, dict(dur=0.4 + 0.1 * i), "comedic stop", ["record-scratch freeze", "'wait what' moment", "rewind"], "premium / emotional", 3, 2000 + i)
    return R


def analyze(st):
    m = st.mean(1); dur = len(m) / SR
    spec = np.abs(np.fft.rfft(m * np.hanning(len(m)))); fr = np.fft.rfftfreq(len(m), 1 / SR)
    cent = float((spec * fr).sum() / (spec.sum() + 1e-9))
    env = np.abs(m); k = max(1, int(0.005 * SR)); env = np.convolve(env, np.ones(k) / k, "same")
    return dict(duration=round(dur, 3), brightness_hz=int(cent), peak_at=round(float(np.argmax(env)) / SR, 3))


def build(out):
    import soundfile as sf
    out = Path(out); out.mkdir(parents=True, exist_ok=True); cat = []
    for r in recipes():
        rng = np.random.default_rng(r["seed"]); y, sync = r["fn"](rng, **r["kw"])
        y = np.asarray(y, np.float64)
        fade = min(len(y) // 8, int(0.004 * SR)); y[-fade:] *= np.linspace(1, 0, fade)[:, None]
        p = out / r["cat"] / f"{r['name']}.flac"; p.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(p), y.astype(np.float32), SR, subtype="PCM_24", format="FLAC")
        anchor = "end" if r["cat"] in ("riser", "reverse") else "peak" if r["cat"] in ("whoosh", "swish", "reverse", "swell") else "onset"
        a = analyze(y)
        cat.append(dict(id=r["name"], category=r["cat"], file=f"{r['cat']}/{r['name']}.flac", role=r["role"], uses=r["uses"], avoid=r["avoid"],
                        energy=r["energy"], anchor=anchor, sync_s=round(sync if anchor != "end" else a["duration"], 3), source="designed (owned)", **a))
    (out / "catalog.json").write_text(json.dumps(dict(_about="Cinematic Editor SFX library. anchor: peak/onset/end; sync_s = seconds from file start to the sync point.",
                                                      sounds=cat), indent=1))
    return cat


KEYS = [("whoosh|swoosh|whip|woosh", "whoosh"), ("swish|swipe|slide", "swish"), ("riser|rise|build|uplifter", "riser"), ("impact|hit|slam|punch|thud", "impact"),
        ("sub|drop|bass", "subdrop"), ("boom|808|vine", "boom"), ("pop|bubble|blip", "pop"), ("click|tick|tap|ui|button", "click"), ("ding|bell|chime|notif|success|cash|coin|register", "ding"),
        ("glitch|static|digital|error|data", "glitch"), ("typ|keyboard|keys", "typing"), ("shutter|camera|flash|photo", "shutter"), ("stamp", "stamp"), ("swell|pad|shimmer", "swell"),
        ("zap|laser", "zap"), ("boing|cartoon|bounce", "boing"), ("sparkle|magic|twinkle|glint", "sparkle"), ("heart", "heartbeat"), ("scratch|rewind", "scratch"),
        ("tape|stop|power ?down|down", "downer"), ("reverse|suck", "reverse")]


def import_pack(folder, out):
    """Your licensed packs: copy into assets/sfx/user/, tag by file name, measure duration/brightness/peak."""
    import soundfile as sf, shutil
    out = Path(out); c = json.loads((out / "catalog.json").read_text()); n = 0
    for f in Path(folder).rglob("*"):
        if f.suffix.lower() not in (".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg"): continue
        cat = next((v for k, v in KEYS if re.search(k, f.stem.lower())), None)
        if not cat: continue
        dst = out / "user" / cat / f.name; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, dst)
        try:
            y, sr = sf.read(str(dst), always_2d=True); a = analyze(y if sr == SR else y)
        except Exception: a = dict(duration=None, brightness_hz=None, peak_at=0)
        base = next((s for s in c["sounds"] if s["category"] == cat), {})
        anchor = base.get("anchor", "onset")
        c["sounds"].append(dict(id="user_" + re.sub(r"\W+", "_", f.stem.lower()), category=cat, file=str(dst.relative_to(out)).replace("\\", "/"), role=base.get("role"),
                                uses=base.get("uses", []), avoid=base.get("avoid", ""), energy=base.get("energy", 2), anchor=anchor,
                                sync_s=a["duration"] if anchor == "end" else a["peak_at"] if anchor == "peak" else 0.0, source=f"user pack: {Path(folder).name}", **a)); n += 1
    (out / "catalog.json").write_text(json.dumps(c, indent=1)); print(f"imported {n} sound(s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--out", default=str(OUT))
    l = sp.add_parser("list"); l.add_argument("--role"); l.add_argument("--category")
    i = sp.add_parser("import"); i.add_argument("folder"); i.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.cmd == "build":
        cat = build(a.out); from collections import Counter
        print(f"{len(cat)} sounds -> {a.out}"); print(dict(Counter(s["category"] for s in cat)))
    elif a.cmd == "list":
        for s in json.loads((OUT / "catalog.json").read_text())["sounds"]:
            if (a.role and a.role not in (s["role"] or "")) or (a.category and s["category"] != a.category): continue
            print(f"{s['id']:28} {s['category']:9} {s['duration']:5.2f}s anchor={s['anchor']:5} energy={s['energy']} | {', '.join(s['uses'][:3])}")
    else:
        import_pack(a.folder, a.out)


if __name__ == "__main__":
    main()
