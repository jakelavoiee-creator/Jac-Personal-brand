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

# ---------- BLG layer (identical to blg_logo.py: Unbounded 900, cream core, blue glow) ----------
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'Unbounded.ttf')
CREAM = np.array([.97, .94, .87], np.float32); BLUE = np.array([.72, .80, 1.0], np.float32)
def letter_mask():
    f = ImageFont.truetype(FONT, int(330 * k)); f.set_variation_by_axes([900])
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); track = 20 * k
    ws = [d.textbbox((0, 0), c, font=f)[2] for c in 'BLG']; x = (W - sum(ws) - 2 * track) / 2
    bb = d.textbbox((0, 0), 'BLG', font=f); y = (H - (bb[3] + bb[1])) / 2
    for c, w in zip('BLG', ws): d.text((x, y), c, font=f, fill=255); x += w + track
    return np.asarray(m, np.float32) / 255
blur = lambda a, r: cv2.GaussianBlur(a, (0, 0), r * k)
core = letter_mask()
glow = blur(core, 12) * .40 + blur(core, 45) * .30 + blur(core, 120) * .18
ys, xs = np.nonzero(core > .5); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
YY = np.arange(H, dtype=np.float32)[:, None]; XX = np.arange(W, dtype=np.float32)[None, :]

def layer(core_gain, glow_gain, white, scale, alpha, soft, flare):
    c = blur(core, soft) if soft > .3 else core
    col = CREAM * (1 - white) + white
    rgb = c[..., None] * col * core_gain + glow[..., None] * BLUE * glow_gain
    a = c * core_gain + glow * glow_gain
    if flare > 0:
        fl = (np.exp(-((YY - cy) / (3 * k)) ** 2) * np.exp(-((XX - cx) / (W * .4)) ** 2) * flare).astype(np.float32)
        rgb += fl[..., None]; a += fl
    a = np.clip(a, 0, 1); rgb = np.minimum(np.clip(rgb, 0, None), a[..., None])
    img = np.dstack([rgb, a]) * alpha
    if abs(scale - 1) > 1e-4:
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((cx, cy), 0, scale), (W, H), flags=cv2.INTER_LINEAR)
    return img

sm = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0.0), 1.0))
def logo_at(t):
    if t < 1.35: return None
    grow = sm((t - 1.35) / 1.05)                    # flies toward camera inside the flash (as the template's text did)
    clear = sm((t - 2.35) / .55)                    # flash ends: white-hot -> cream, glow settles
    breathe = .5 + .5 * math.sin((t - 2.9) * 2 * math.pi / 2.0) if t > 2.9 else .5
    return layer(core_gain=1.0, glow_gain=1 + 2.2 * (1 - clear) + .25 * breathe * clear, white=1 - clear,
                 scale=(.35 + .65 * grow) * (1 + .02 * sm((t - 2.9) / 3.5)), alpha=sm((t - 1.35) / .4),
                 soft=6 * (1 - grow), flare=1.2 * math.exp(-((t - 2.45) / .12) ** 2))

# ---------- run ----------
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
stills = set(map(int, A.stills.split(','))) if A.stills else None
enc = None
if not stills:
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '60', '-i', '-',
                            '-i', A.src, '-map', '0:v', '-map', '1:a?', '-c:a', 'aac', '-b:a', '256k', '-shortest',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                            '-maxrate', '100M', '-bufsize', '200M', '-movflags', '+faststart', A.out], stdin=subprocess.PIPE)
# cover-fit the recording to 16:9
s = max(W / sw, H / sh); bw, bh = round(sw * s), round(sh * s); ox, oy = (bw - W) // 2, (bh - H) // 2
f = 0; fsz = sw * sh * 3
while True:
    buf = dec.stdout.read(fsz)
    if len(buf) < fsz: break
    if stills is None or f in stills:
        fr = clean(np.frombuffer(buf, np.uint8).reshape(sh, sw, 3).copy(), f)
        bg = cv2.resize(fr, (bw, bh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + H, ox:ox + W].astype(np.float32) / 255
        L = logo_at(f / SFPS)
        if L is not None:
            rgb = L[..., 2::-1]                      # logo is RGB premultiplied -> BGR
            bg = bg * (1 - L[..., 3:]) + rgb
        out = (np.clip(bg, 0, 1) * 255 + .5).astype(np.uint8)
        if stills: cv2.imwrite(f'{os.path.splitext(A.out)[0]}_{f:04d}.png', cv2.resize(out, (960, 540), interpolation=cv2.INTER_AREA))
        else: enc.stdin.write(out.tobytes())
    f += 1
dec.wait()
if enc: enc.stdin.close(); enc.wait()
print(f'{f} frames')
