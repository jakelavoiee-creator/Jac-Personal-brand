#!/usr/bin/env python3
"""BLG logo overlays with a transparent background, for layering on top of the VJ loops.

Look (locked): Unbounded at weight 900 (Black), cream core, soft blue glow.
Clips (120 BPM grid, the same as the BLG visuals loops, so tempo sync matches):
  intro : 4 s    BLG forms out of a flash and settles
  hold  : 8 s    seamless 4-bar loop: glow pulses on every beat, a light sweep crosses the letters in bar 4
  hit   : 1.5 s  white-hot flash + zoom punch, fades to nothing (fire it on drops)

  python3 blg_logo.py --out vj/out/logo                 4K 60 fps, HAP Alpha + ProRes 4444 .mov
  python3 blg_logo.py --out /tmp/p --preview bg.mp4     small preview composited over a loop
"""
import argparse, os, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('--out', default='vj/out/logo')
ap.add_argument('--width', type=int, default=3840)
ap.add_argument('--fps', type=int, default=60)
ap.add_argument('--bpm', type=float, default=120)
ap.add_argument('--only', default='intro,hold,hit')
ap.add_argument('--preview', help='background video: write small composited MP4 previews instead')
ap.add_argument('--formats', default='hap,prores')
A = ap.parse_args()

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'Unbounded.ttf')
W = A.width; H = W * 9 // 16; k = W / 1920.0; FPS = A.fps
BEAT = 60.0 / A.bpm * FPS                      # frames per beat (30 at 120 BPM, 60 fps)
CREAM = np.array([.97, .94, .87], np.float32); BLUE = np.array([.72, .80, 1.0], np.float32)

# ---------- static layers ----------
def letter_mask():
    f = ImageFont.truetype(FONT, int(330 * k)); f.set_variation_by_axes([900])
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); track = 20 * k
    ws = [d.textbbox((0, 0), c, font=f)[2] for c in 'BLG']; x = (W - sum(ws) - 2 * track) / 2
    bb = d.textbbox((0, 0), 'BLG', font=f); y = (H - (bb[3] + bb[1])) / 2
    for c, w in zip('BLG', ws): d.text((x, y), c, font=f, fill=255); x += w + track
    return np.asarray(m, np.float32) / 255

def blur(a, r):
    return cv2.GaussianBlur(a, (0, 0), r * k)

core = letter_mask()
glow = blur(core, 12) * .40 + blur(core, 45) * .30 + blur(core, 120) * .18
ys, xs = np.nonzero(core > .5); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
XX = np.arange(W, dtype=np.float32)[None, :]; YY = np.arange(H, dtype=np.float32)[:, None]

def flare(strength, width_frac=.45, thick=3.0):
    """horizontal anamorphic light line through the logo centre (like the light lines in the loops)"""
    if strength <= 0: return None
    return (np.exp(-((YY - cy) / (thick * k)) ** 2) * np.exp(-((XX - cx) / (W * width_frac)) ** 2) * strength).astype(np.float32)

def compose(core_gain=1.0, glow_gain=1.0, white=0.0, reveal=None, sweep=None, fl=None, scale=1.0, alpha=1.0, soft=0.0):
    """premultiplied RGBA float32. white: push the core to pure white. reveal: per-pixel 0..1 mask."""
    c = core if reveal is None else core * reveal
    g = glow if reveal is None else glow * reveal
    if soft > 0: c = blur(c, soft)
    col = CREAM * (1 - white) + white
    rgb = c[..., None] * col * core_gain + g[..., None] * BLUE * glow_gain
    a = c * core_gain + g * glow_gain
    if sweep is not None:                       # warm light band crossing the letters, with a halo where it hits
        s = sweep * c
        halo = blur(s, 10) * 1.2 + blur(s, 40) * .9
        warm = np.array([1.0, .78, .45], np.float32)
        rgb = rgb * (1 - .55 * s[..., None]) + s[..., None] * warm * 1.2 + halo[..., None] * warm
        a += halo
    if fl is not None:
        rgb += fl[..., None] * np.array([1.0, .95, .9], np.float32); a += fl
    rgb = np.clip(rgb, 0, None); a = np.clip(a, 0, 1)
    rgb = np.minimum(rgb, a[..., None])          # stay valid premultiplied
    img = np.dstack([rgb, a]) * alpha
    if abs(scale - 1) > 1e-4:
        M = cv2.getRotationMatrix2D((cx, cy), 0, scale)
        img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    return img

def pulse(f):                                     # beat envelope: 1 on the beat, decays ~0.15 s
    t = (f % BEAT) / FPS
    return math.exp(-t / .15)

ease_out = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3

# ---------- clips ----------
def intro(f, n):
    t = f / FPS
    r = ease_out((t - .25) / 1.6)                 # reveal radius grows out of the centre
    half = (x1 - x0) / 2 * 1.15 * r
    rev = np.clip(1 - (np.abs(XX - cx) - half) / (60 * k), 0, 1).astype(np.float32) * np.ones((H, 1), np.float32)
    flash = math.exp(-((t - .3) / .18) ** 2)       # bright flash at 0.3 s
    fl = flare(1.4 * flash + .5 * math.exp(-max(t - .3, 0) / .8) * (t > .3), width_frac=.15 + .5 * r)
    soft = 14 * (1 - ease_out((t - .3) / 1.4))
    settle = ease_out((t - .3) / 2.2)
    end_fade = 1.0
    return compose(core_gain=.4 + .6 * settle, glow_gain=1 + 2.2 * flash + .6 * (1 - settle) + .6 * pulse(f) * (t > 2.4),
                   white=.6 * flash, reveal=rev, fl=fl, scale=1.10 - .10 * settle, soft=soft, alpha=end_fade)

def hold(f, n):
    p = pulse(f); bar = BEAT * 4
    s = None
    tb = (f - 3 * bar) / bar                     # sweep during bar 4, finished before the loop wraps
    if 0 <= tb < .9:
        u = tb / .9; u = u * u * (3 - 2 * u)        # ease in-out so the band lingers on the letters
        pos = x0 - 300 * k + u * (x1 - x0 + 600 * k)
        d = (XX - pos) + (YY - cy) * .45          # slanted band, like the loops' diagonal light lines
        s = (np.exp(-(d / (70 * k)) ** 2) * .9).astype(np.float32)
    fl = flare(.35 * p, width_frac=.35)
    return compose(core_gain=.92 + .08 * p, glow_gain=1 + .7 * p, sweep=s, fl=fl, scale=1 + .006 * p)

def hit(f, n):
    t = f / FPS
    punch = ease_out(t / .5)
    fade = 1 - ease_out((t - .25) / 1.2)
    fl = flare(1.6 * math.exp(-t / .25), width_frac=.6, thick=4)
    return compose(core_gain=1, glow_gain=1 + 3 * math.exp(-t / .2), white=math.exp(-t / .3),
                   fl=fl, scale=1 + .14 * punch, alpha=max(fade, 0))

CLIPS = {'intro': (intro, 4 * FPS), 'hold': (hold, int(round(16 * BEAT))), 'hit': (hit, int(1.5 * FPS))}

# ---------- output ----------
os.makedirs(A.out, exist_ok=True)
def unpremult8(img):
    a = img[..., 3:4]; rgb = np.where(a > 1e-4, img[..., :3] / np.maximum(a, 1e-4), 0)
    return (np.dstack([np.clip(rgb, 0, 1), a]) * 255 + .5).astype(np.uint8)

for name in A.only.split(','):
    fn, n = CLIPS[name]
    if A.preview:
        out = os.path.join(A.out, f'BLG_{name}_preview.mp4')
        pw, ph = 960, 540
        cmd = ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', A.preview,
               '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-filter_complex', f'[0:v]scale={pw}:{ph},fps={FPS}[b];[1:v]scale={pw}:{ph}[l];[b][l]overlay=shortest=1:format=auto,format=yuv420p',
               '-frames:v', str(n * 2 if name == 'hold' else n), '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', out]
        reps = 2 if name == 'hold' else 1
    else:
        reps = 1; cmd = None
    procs = []
    if cmd: procs.append(subprocess.Popen(cmd, stdin=subprocess.PIPE))
    else:
        base = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
        if 'hap' in A.formats:
            procs.append(subprocess.Popen(base + ['-c:v', 'hap', '-format', 'hap_alpha', '-chunks', '4',
                                                 os.path.join(A.out, f'BLG_{name}_{W}x{H}_HAP-alpha.mov')], stdin=subprocess.PIPE))
        if 'prores' in A.formats:
            procs.append(subprocess.Popen(base + ['-c:v', 'prores_ks', '-profile:v', '4', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0',
                                                 os.path.join(A.out, f'BLG_{name}_{W}x{H}_ProRes4444.mov')], stdin=subprocess.PIPE))
    for r in range(reps):
        for f in range(n):
            buf = unpremult8(fn(f, n)).tobytes()
            for p in procs: p.stdin.write(buf)
    for p in procs: p.stdin.close(); p.wait()
    print(f'{name}: {n} frames ({n / FPS:.2f} s)')
