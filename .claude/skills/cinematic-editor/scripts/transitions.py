#!/usr/bin/env python3
"""Cut-centred transitions for talking-head / product edits.

Every transition here is built as an effect on whichever clip is on screen, mirrored around the cut:
u in [-1, 0) is the outgoing clip (A) approaching the cut, u in [0, 1] is the incoming clip (B) leaving it.
No cross-blending of two clips is needed, which is how most "seamless" editor transitions are built
(whip pan, zoom-through, spin, glitch, flash): the motion blur hides the cut.

Each entry in SPECS gives the default duration and the sound recipe (catalog categories from
sfx-mastery/references/sfx-catalog.json), with the offset in seconds relative to the cut and the gain
in dB relative to the voice.

CLI preview:  python3 transitions.py demo A.mp4 B.mp4 --type whip_left --out demo.mp4
"""
import math, sys
import numpy as np

# ------------------------------------------------------------------ easing
def ease_in(x, p=3):  return x ** p
def ease_out(x, p=3): return 1 - (1 - x) ** p
def ease_io(x):       return 3 * x * x - 2 * x * x * x


# ------------------------------------------------------------------ primitives
def _affine(img, s=1.0, tx=0.0, ty=0.0, rot=0.0):
    import cv2
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s); M[0, 2] += tx; M[1, 2] += ty
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _dir_blur(img, length, angle_deg):
    """Directional motion blur (the thing that sells a whip)."""
    import cv2
    L = int(abs(length))
    if L < 2: return img
    k = np.zeros((L, L), np.float32); k[L // 2, :] = 1.0 / L
    R = cv2.getRotationMatrix2D((L / 2 - 0.5, L / 2 - 0.5), angle_deg, 1.0)
    k = cv2.warpAffine(k, R, (L, L)); k /= max(k.sum(), 1e-6)
    return cv2.filter2D(img, -1, k)


def _zoom_blur(img, strength, steps=6):
    """Radial zoom blur: average of progressively scaled copies."""
    if strength < 0.01: return img
    acc = img.astype(np.float32)
    for i in range(1, steps):
        acc += _affine(img, 1 + strength * i / steps).astype(np.float32)
    return (acc / steps).astype(np.uint8)


def _rgb_split(img, dx):
    out = img.copy(); d = int(dx)
    if d == 0: return out
    out[..., 2] = np.roll(img[..., 2], d, 1); out[..., 0] = np.roll(img[..., 0], -d, 1)
    return out


# ------------------------------------------------------------------ transitions
def whip(img, u, direction=(1, 0)):
    """Whip pan. A accelerates out (ease-in), B decelerates in (ease-out) from the opposite side.
    Peak shift 35% of frame width with blur = 22% width at the cut."""
    h, w = img.shape[:2]; dx, dy = direction
    if u < 0:
        p = ease_in(1 + u)             # 0 -> 1 approaching cut
        shift = p * 0.35
    else:
        p = ease_out(u)                # 0 -> 1 leaving cut
        shift = -(1 - p) * 0.35
    mag = (1 - abs(u)) ** 2            # blur strongest at the cut
    out = _affine(img, 1.0 + 0.06 * mag, -dx * shift * w, -dy * shift * h)
    return _dir_blur(out, 0.22 * w * mag, math.degrees(math.atan2(dy, dx)))


def zoom_through(img, u):
    """Zoom-through. A punches toward camera to 1.8x with radial blur; B lands from 1.6x down to 1.0x."""
    if u < 0:
        p = ease_in(1 + u); s = 1 + 0.8 * p
    else:
        p = ease_out(u); s = 1.6 - 0.6 * p
    mag = (1 - abs(u)) ** 2
    return _zoom_blur(_affine(img, s), 0.25 * mag)


def zoom_out(img, u):
    """Reverse zoom-through: A pulls back to 0.7x, B starts big and settles."""
    if u < 0:
        p = ease_in(1 + u); s = 1 - 0.3 * p
    else:
        p = ease_out(u); s = 1.35 - 0.35 * p
    mag = (1 - abs(u)) ** 2
    return _zoom_blur(_affine(img, max(s, 0.7) if u < 0 else s), 0.18 * mag)


def spin(img, u, deg=90):
    """Spin transition: rotate A out to +deg/2, B in from -deg/2, with a slight zoom to hide corners."""
    if u < 0: rot = ease_in(1 + u) * deg / 2
    else:     rot = -(1 - ease_out(u)) * deg / 2
    mag = (1 - abs(u)) ** 2
    out = _affine(img, 1.25 + 0.2 * mag, rot=rot)
    return _zoom_blur(out, 0.1 * mag)


def glitch(img, u, seed=0):
    """Digital glitch: RGB split, horizontal slice offsets and a 1-frame block shuffle around the cut."""
    rng = np.random.default_rng(seed + int((u + 1) * 50))
    h, w = img.shape[:2]; mag = (1 - abs(u)) ** 1.5
    out = _rgb_split(img, 0.03 * w * mag * (1 if rng.random() > 0.5 else -1))
    for _ in range(int(10 * mag)):
        y = rng.integers(0, h - 10); hh = rng.integers(4, max(5, h // 18))
        out[y:y + hh] = np.roll(out[y:y + hh], int(rng.integers(-1, 2) * 0.08 * w * mag), 1)
    if mag > 0.85:  # crush to a few levels on the cut frames
        out = (out // 64) * 64 + 32
    return out


def flash(img, u):
    """White dip: 2 frames up to white, 4 frames back down (asymmetric, like a photo flash)."""
    k = (1 + u) ** 6 if u < 0 else (1 - u) ** 2
    return (img * (1 - k) + 255 * k).astype(np.uint8)


def light_leak(img, u, color=(255, 170, 90)):
    """Warm film-burn sweep from left to right, peaking at the cut (additive / screen blend)."""
    h, w = img.shape[:2]
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    centre = 0.5 + 0.6 * u; mag = (1 - abs(u)) ** 2.2
    band = np.exp(-((x - centre) ** 2) / 0.03) * mag
    leak = band * np.array(color[::-1], np.float32)[None, None, :] / 255
    f = img.astype(np.float32) / 255
    return ((1 - (1 - f) * (1 - leak)) * 255).astype(np.uint8)   # screen


def shake(img, u, amp=0.025, seed=3):
    """Impact shake (used on hits / stamps, not a scene change). Decays over the window."""
    h, w = img.shape[:2]; rng = np.random.default_rng(seed + int((u + 1) * 40))
    mag = max(0.0, 1 - abs(u)) ** 2
    return _affine(img, 1.04, rng.uniform(-1, 1) * amp * w * mag, rng.uniform(-1, 1) * amp * h * mag, rng.uniform(-1, 1) * 1.5 * mag)


TYPES = {
    "whip_left":  lambda i, u: whip(i, u, (1, 0)),
    "whip_right": lambda i, u: whip(i, u, (-1, 0)),
    "whip_up":    lambda i, u: whip(i, u, (0, 1)),
    "whip_down":  lambda i, u: whip(i, u, (0, -1)),
    "zoom_in":    zoom_through,
    "zoom_out":   zoom_out,
    "spin":       spin,
    "glitch":     glitch,
    "flash":      flash,
    "light_leak": light_leak,
    "shake":      shake,
}

# duration = total window in seconds (split evenly around the cut unless noted)
# sound = [(catalog category, offset s vs cut, gain dB vs voice)]
SPECS = {
    "whip_left":  dict(dur=0.30, sound=[("whoosh_short", -0.10, -8)]),
    "whip_right": dict(dur=0.30, sound=[("whoosh_short", -0.10, -8)]),
    "whip_up":    dict(dur=0.30, sound=[("whoosh_short", -0.10, -8)]),
    "whip_down":  dict(dur=0.30, sound=[("whoosh_short", -0.10, -8)]),
    "zoom_in":    dict(dur=0.40, sound=[("whoosh_zoom", -0.18, -7), ("impact_low", 0.0, -14)]),
    "zoom_out":   dict(dur=0.40, sound=[("whoosh_zoom", -0.18, -9)]),
    "spin":       dict(dur=0.40, sound=[("whoosh_medium", -0.20, -8)]),
    "glitch":     dict(dur=0.25, sound=[("glitch", -0.04, -10)]),
    "flash":      dict(dur=0.25, sound=[("camera_flash", -0.03, -8), ("impact_low", 0.0, -16)]),
    "light_leak": dict(dur=0.60, sound=[("whoosh_medium", -0.25, -14)]),
    "shake":      dict(dur=0.30, sound=[("impact_low", 0.0, -10)]),
}


def apply(name, img, t, t_cut, dur=None):
    """Apply transition `name` to `img` shown at time t, for a cut at t_cut. Returns img unchanged outside the window."""
    d = dur or SPECS[name]["dur"]; half = d / 2
    if not (t_cut - half <= t < t_cut + half): return img
    u = (t - t_cut) / half
    return TYPES[name](img, max(-1.0, min(1.0, u)))


def demo(a_path, b_path, kind, out, fps=30):
    import cv2, subprocess
    ca, cb = cv2.VideoCapture(a_path), cv2.VideoCapture(b_path)
    w, h = int(ca.get(3)), int(ca.get(4))
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(fps * 1.0); cut = n / fps
    for i in range(2 * n):
        t = i / fps; src = ca if t < cut else cb
        ok, f = src.read()
        if not ok: break
        if f.shape[1] != w: f = cv2.resize(f, (w, h))
        enc.stdin.write(apply(kind, f, t, cut).tobytes())
    enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("demo"); d.add_argument("a"); d.add_argument("b"); d.add_argument("--type", default="whip_left", choices=sorted(TYPES)); d.add_argument("--out", required=True)
    sp.add_parser("list")
    a = p.parse_args()
    if a.cmd == "list":
        for k, v in SPECS.items(): print(f"{k:11} {v['dur']:.2f}s  sound: {v['sound']}")
    else:
        demo(a.a, a.b, a.type, a.out)
