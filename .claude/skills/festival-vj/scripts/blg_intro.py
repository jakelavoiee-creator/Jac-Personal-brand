#!/usr/bin/env python3
"""Walk-on intro: take the loading/hyperspace template, erase its "YOUR IMAGE HERE" text, and reveal the BLG logo
(same look, size and position as the BLG hold loop, so the VJ can cut straight from the intro into the hold loop).

  python3 blg_intro.py --in template.mov --out BLG_walkon_intro_4k60.mp4 [--width 3840] [--frames-only 0,100,200]
"""
import argparse, subprocess, json, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('--in', dest='src', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--width', type=int, default=3840)
ap.add_argument('--stills', help='comma list of frame numbers: write PNG stills instead of the video')
A = ap.parse_args()

pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                                '-of', 'json', A.src], capture_output=True, text=True).stdout)['streams'][0]
sw, sh = pr['width'], pr['height']; a, b = map(int, pr['r_frame_rate'].split('/')); SFPS = a / b
W = A.width; H = W * 9 // 16; k = W / 1920.0

# ---------- the template's text: where it is, when it is there (measured on the 1288x714 recording, scaled) ----------
sx, sy = sw / 1288, sh / 714
BOX = (int(440 * sx), int(175 * sy), int(860 * sx), int(530 * sy))   # text block + its glow
TEXT_FROM, DARK_FROM = int(1.30 * SFPS), int(2.50 * SFPS)           # text appears inside the flash / flash is over

def clean(frame, f):
    if f < TEXT_FROM: return frame
    x0, y0, x1, y1 = BOX
    m = np.zeros(frame.shape[:2], np.uint8)
    if f >= DARK_FROM:   # dark star field: erase just the bright text pixels + halo
        roi = frame[y0:y1, x0:x1].max(axis=2)
        mm = (roi > 38).astype(np.uint8) * 255
        m[y0:y1, x0:x1] = cv2.dilate(mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
    else:                # inside the white flash the text is low-contrast: fill the whole block
        cv2.ellipse(m, ((x0 + x1) // 2, (y0 + y1) // 2), ((x1 - x0) // 2, (y1 - y0) // 2), 0, 0, 360, 255, -1)
    out = cv2.inpaint(frame, m, 9, cv2.INPAINT_TELEA)
    if f < DARK_FROM:    # smooth the filled patch so it reads as the flash core, not a smudge
        soft = cv2.GaussianBlur(out, (0, 0), 25)
        w = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 20)[..., None]
        out = (out * (1 - w) + soft * w).astype(np.uint8)
    return out

# ---------- BLG hologram layer: Unbounded 900, white-cyan core, rightward blur smear, chroma fringe, scanlines ----------
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'Unbounded.ttf')
def letter_mask():
    f = ImageFont.truetype(FONT, int(330 * k)); f.set_variation_by_axes([900])
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); track = 20 * k
    ws = [d.textbbox((0, 0), c, font=f)[2] for c in 'BLG']; x = (W - sum(ws) - 2 * track) / 2
    bb = d.textbbox((0, 0), 'BLG', font=f); y = (H - (bb[3] + bb[1])) / 2
    for c, w in zip('BLG', ws): d.text((x, y), c, font=f, fill=255); x += w + track
    return np.asarray(m, np.float32) / 255
blur = lambda a, r: cv2.GaussianBlur(a, (0, 0), r * k)
def smear(a, L):        # one-sided horizontal motion blur: light trails off to the right
    n = int(L * 6 * k) | 1; x = np.arange(n, dtype=np.float32)
    ker = np.exp(-x / (L * k)); ker /= ker.sum()
    return cv2.filter2D(a, -1, ker[::-1][None, :].copy(), anchor=(n - 1, 0), borderType=cv2.BORDER_CONSTANT)   # dst(x) = sum k(i) src(x - i): trail to the right
core = letter_mask()
sh_px = max(1, int(round(2.5 * k)))
coreR = np.roll(core, -sh_px, axis=1); coreB = np.roll(core, sh_px, axis=1)
sm_short, sm_long = smear(core, 14), smear(core, 70)
glow1, glow2 = blur(core, 30), blur(core, 110)
ys, xs = np.nonzero(core > .5); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
YY = np.arange(H, dtype=np.float32)[:, None]; XX = np.arange(W, dtype=np.float32)[None, :]
SCAN_P = max(4, int(round(4 * k)))                       # scanline period in px
rng_grain = np.random.default_rng(7)
GRAIN = [rng_grain.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

def holo(t, frame, white=0.0, gain=1.0, smear_gain=1.0, glow_gain=1.0, scale=1.0, alpha=1.0, soft=0.0, flare=0.0, glitch=True):
    """premultiplied RGB + alpha, float32, RGB order"""
    c, cR, cB = core, coreR, coreB
    if soft > .3: c, cR, cB = blur(c, soft), blur(cR, soft), blur(cB, soft)
    w = white
    R = cR * (.92 + .08 * w) * gain; G = c * (.97 + .03 * w) * gain; B = cB * gain
    # trails: near = icy white-cyan, far = deep blue
    R += sm_short * .55 * smear_gain + sm_long * .10 * smear_gain
    G += sm_short * .80 * smear_gain + sm_long * .35 * smear_gain
    B += sm_short * 1.0 * smear_gain + sm_long * .85 * smear_gain
    # bloom
    R += (glow1 * .10 + glow2 * .03) * glow_gain; G += (glow1 * .30 + glow2 * .12) * glow_gain; B += (glow1 * .55 + glow2 * .30) * glow_gain
    rgb = np.dstack([R, G, B])
    if flare > 0:
        fl = (np.exp(-((YY - cy) / (3 * k)) ** 2) * np.exp(-((XX - cx) / (W * .4)) ** 2) * flare).astype(np.float32)
        rgb += fl[..., None] * np.array([.8, .92, 1.0], np.float32)
    # hologram scanlines (drift 1 px/frame, period SCAN_P -> loops cleanly) + grain + tiny flicker
    scan = .80 + .20 * (.5 + .5 * np.cos(2 * np.pi * (YY + frame) / SCAN_P)).astype(np.float32)
    rgb *= (scan * (1 - .7 * w) + 1 * .7 * w)[..., None]
    g = cv2.resize(GRAIN[frame % 6], (W, H), interpolation=cv2.INTER_NEAREST)
    rgb *= (1 + .07 * g)[..., None]
    rgb *= 1 + .025 * math.sin(frame * 2.3) * math.sin(frame * .71)
    rgb = np.clip(rgb, 0, None)
    a = np.clip(rgb.max(axis=2), 0, 1)                   # light-only layer: alpha follows brightness
    rgb = np.minimum(rgb, a[..., None])
    img = np.dstack([rgb, a]) * alpha
    if glitch:   # rare horizontal slice tear, 3 frames, twice per 8 s cycle
        ph = frame % 480
        for g0, seed in ((131, 1), (377, 2)):
            if g0 <= ph < g0 + 3:
                r = np.random.default_rng(seed * 100 + ph)
                for _ in range(3):
                    y0 = int(cy + r.uniform(-.09, .09) * H); hh = int(r.uniform(.006, .02) * H)
                    img[y0:y0 + hh] = np.roll(img[y0:y0 + hh], int(r.uniform(-30, 30) * k), axis=1)
    if abs(scale - 1) > 1e-4:
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((cx, cy), 0, scale), (W, H), flags=cv2.INTER_LINEAR)
    return img

sm = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0.0), 1.0))
T_END = None   # set after decoding: end of the template video (s)
def heartbeat(t):
    """lub-dub at 60 BPM, anchored to the end of the template so the linger lines up with the heartbeat loop"""
    ph = (t - (T_END or 0)) % 1.0
    e = lambda x: 0.0 if x < 0 else min(1.0, x / .025) * math.exp(-x / .13)
    return e(ph) + .55 * e(ph - .27)

def logo_at(t, frame):
    if t < 1.35: return None
    grow = sm((t - 1.35) / 1.05); clear = sm((t - 2.35) / .55)
    hb = heartbeat(t) * sm((t - 2.9) / .6)
    return holo(t, frame, white=1 - clear, gain=.9 + .12 * hb, smear_gain=(.8 + .9 * hb) * clear + 1.6 * (1 - clear),
                glow_gain=1 + 1.4 * hb + 2.0 * (1 - clear), scale=(.35 + .65 * grow) * (1 + .012 * hb),
                alpha=sm((t - 1.35) / .4), soft=6 * (1 - grow), flare=1.2 * math.exp(-((t - 2.45) / .12) ** 2), glitch=clear > .99)

# ---------- run ----------
LINGER = float(os.environ.get('BLG_LINGER', 16))      # seconds of BLG-only heartbeat after the template ends (multiple of 1 s)
stills = set(map(int, A.stills.split(','))) if A.stills else None
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.src, '-vf', 'fps=60', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
fsz = sw * sh * 3; NSRC = len(raw) // fsz; T_END = NSRC / 60.0
NTOT = NSRC + int(LINGER * 60)
enc = None
if not stills:
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '60', '-i', '-',
                            '-i', A.src, '-map', '0:v', '-map', '1:a?', '-c:a', 'aac', '-b:a', '256k', '-af', 'apad',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                            '-maxrate', '100M', '-bufsize', '200M', '-movflags', '+faststart', '-t', f'{NTOT / 60:.4f}', A.out], stdin=subprocess.PIPE)
s = max(W / sw, H / sh); bw, bh = round(sw * s), round(sh * s); ox, oy = (bw - W) // 2, (bh - H) // 2
last_bg = None
for f in range(NTOT):
    if stills is not None and f not in stills: continue
    t = f / 60.0
    if f < NSRC:
        fr = clean(np.frombuffer(raw, np.uint8, fsz, f * fsz).reshape(sh, sw, 3).copy(), int(f * SFPS / 60))
        bg = cv2.resize(fr, (bw, bh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + H, ox:ox + W].astype(np.float32) / 255
        if f == NSRC - 1: last_bg = bg
    else:
        if last_bg is None:
            fr = clean(np.frombuffer(raw, np.uint8, fsz, (NSRC - 1) * fsz).reshape(sh, sw, 3).copy(), NSRC)
            last_bg = cv2.resize(fr, (bw, bh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + H, ox:ox + W].astype(np.float32) / 255
        bg = last_bg
    bg = bg * (1 - sm((t - (T_END - .8)) / 1.6))          # star field fades to pure black: only the hologram remains
    # frame index for scanlines / glitch / grain counts from the end of the template, so the linger matches the loop
    L = logo_at(t, f - NSRC + 480 * 100)
    if L is not None: bg = bg * (1 - L[..., 3:]) + L[..., 2::-1]
    out = (np.clip(bg, 0, 1) * 255 + .5).astype(np.uint8)
    if stills: cv2.imwrite(f'{os.path.splitext(A.out)[0]}_{f:04d}.png', cv2.resize(out, (960, 540), interpolation=cv2.INTER_AREA))
    else: enc.stdin.write(out.tobytes())
if enc: enc.stdin.close(); enc.wait()
print(f'{NTOT} frames ({NTOT / 60:.2f} s): template {T_END:.2f} s + linger {LINGER:.0f} s')

# ---------- seamless heartbeat loop (8 s, 60 BPM) on black, to keep playing after the intro ----------
if not stills and os.environ.get('BLG_LOOP', '1') == '1':
    lp = os.path.splitext(A.out)[0] + '_HEARTBEAT_LOOP.mp4'
    e2 = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '60', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                           '-maxrate', '100M', '-bufsize', '200M', '-movflags', '+faststart', lp], stdin=subprocess.PIPE)
    for f in range(480):
        t = T_END + f / 60.0
        L = logo_at(t, f + 480 * 100)
        e2.stdin.write((np.clip(L[..., 2::-1], 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    e2.stdin.close(); e2.wait(); print('loop:', lp)
