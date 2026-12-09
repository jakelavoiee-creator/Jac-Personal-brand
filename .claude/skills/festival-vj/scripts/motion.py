#!/usr/bin/env python3
"""motion.py: read a VJ clip's MOTION, not just its frames.

Decodes every frame (native fps) and measures movement between consecutive frames with dense optical flow:
speed, direction, zoom (divergence), spin (curl), camera shake, flashes, cuts, colour drift, and tempo (BPM).
Writes a report Claude reads alongside "motion strips": consecutive-frame runs with flow maps and motion trails.

  python3 motion.py CLIP.mp4 [--out DIR] [--start 0] [--dur 60] [--width 320] [--strips 8]
"""
import argparse, json, math, os, sys
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('clip'); ap.add_argument('--out'); ap.add_argument('--start', type=float, default=0)
ap.add_argument('--dur', type=float, default=90); ap.add_argument('--width', type=int, default=320)
ap.add_argument('--strips', type=int, default=8); ap.add_argument('--strip-len', type=int, default=10)
a = ap.parse_args()

out = a.out or os.path.splitext(a.clip)[0] + '_motion'
os.makedirs(out, exist_ok=True)
cap = cv2.VideoCapture(a.clip)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
cap.set(cv2.CAP_PROP_POS_MSEC, a.start * 1000)
W = a.width
frames, grays = [], []
while len(frames) < int(a.dur * fps):
    ok, f = cap.read()
    if not ok: break
    h = int(round(f.shape[0] * W / f.shape[1] / 2)) * 2
    s = cv2.resize(f, (W, h), interpolation=cv2.INTER_AREA)
    frames.append(s); grays.append(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY))
n = len(frames)
if n < 3: sys.exit('could not decode clip')
H = frames[0].shape[0]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rx, ry = xx - W / 2, yy - H / 2
rn = np.sqrt(rx ** 2 + ry ** 2) + 1e-3
rx, ry = rx / rn, ry / rn

speed, tx, ty, div, curl, bright, sat, flows = [], [], [], [], [], [], [], []
for i in range(n):
    hsv = cv2.cvtColor(frames[i], cv2.COLOR_BGR2HSV)
    bright.append(float(hsv[..., 2].mean() / 255)); sat.append(float(hsv[..., 1].mean() / 255))
    if i == 0:
        speed.append(0); tx.append(0); ty.append(0); div.append(0); curl.append(0); flows.append(None); continue
    fl = cv2.calcOpticalFlowFarneback(grays[i - 1], grays[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
    flows.append(fl)
    fx, fy = fl[..., 0], fl[..., 1]
    speed.append(float(np.sqrt(fx ** 2 + fy ** 2).mean() / W * 100))   # % of frame width per frame
    tx.append(float(np.median(fx) / W * 100)); ty.append(float(np.median(fy) / W * 100))
    div.append(float((fx * rx + fy * ry).mean() / W * 100))            # + = expanding / zooming in
    curl.append(float((fx * -ry + fy * rx).mean() / W * 100))          # + = clockwise spin
speed, tx, ty, div, curl, bright, sat = map(np.array, (speed, tx, ty, div, curl, bright, sat))
t = a.start + np.arange(n) / fps

def smooth(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, mode='same')

# shake = high-frequency jitter of global translation (camera "earthquake")
jit = np.sqrt((tx - smooth(tx, fps / 6)) ** 2 + (ty - smooth(ty, fps / 6)) ** 2)
# flashes = sharp brightness jumps; cuts = colour-histogram breaks that are not flashes
dB = np.diff(bright, prepend=bright[0])
flashes = [round(float(t[i]), 3) for i in range(1, n) if dB[i] > 0.12 and dB[i] == dB[max(0, i - 3):i + 4].max()]
cuts = []
prevh = None
for i in range(n):
    hh = cv2.calcHist([cv2.cvtColor(frames[i], cv2.COLOR_BGR2HSV)], [0, 1], None, [24, 8], [0, 180, 0, 256]); cv2.normalize(hh, hh)
    if prevh is not None and cv2.compareHist(prevh, hh, cv2.HISTCMP_CORREL) < 0.45 and abs(dB[i]) < 0.12: cuts.append(round(float(t[i]), 3))
    prevh = hh

# tempo from onsets of motion + brightness, autocorrelation over 70-180 BPM
on = np.maximum(np.diff(speed / (speed.max() + 1e-6) + bright, prepend=0), 0)
on = on - on.mean()
ac = np.correlate(on, on, mode='full')[n - 1:]
cands = []
for bpm in np.arange(70, 180.01, 0.25):
    lag = 60 * fps / bpm
    if lag + 1 >= n: continue
    lo = int(lag); fr = lag - lo
    v = ac[lo] * (1 - fr) + ac[lo + 1] * fr
    cands.append((v, bpm))
cands.sort(reverse=True)
tempo = []
for v, b in cands:
    if all(abs(b - c) > 3 for c in tempo): tempo.append(float(b))
    if len(tempo) == 3: break
house = next((b for b in tempo if 115 <= b <= 135), None) or next((b * 2 for b in tempo if 57.5 <= b <= 67.5), None)

# colour: dominant hues per half-second (saturation x value weighted)
def hue_name(hdeg):
    names = [(15, 'red'), (40, 'orange'), (65, 'yellow'), (160, 'green'), (200, 'cyan'), (255, 'blue'), (290, 'violet'), (335, 'magenta'), (360, 'red')]
    return next(nm for lim, nm in names if hdeg < lim)
palette = []
step = max(1, int(fps / 2))
for i in range(0, n, step):
    hsv = cv2.cvtColor(frames[i], cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
    w = hsv[:, 1] / 255 * hsv[:, 2] / 255
    hist, _ = np.histogram(hsv[:, 0] * 2, bins=36, range=(0, 360), weights=w)
    top = [int(b * 10 + 5) for b in np.argsort(hist)[::-1][:2] if hist[b] > 0.02 * w.size * 0.05]
    palette.append({'t': round(float(t[i]), 2), 'hues': [hue_name(h) for h in top], 'sat': round(float(sat[i]), 2), 'bright': round(float(bright[i]), 2)})

def describe(i0, i1):
    sl = slice(i0, i1)
    s, d, c, j = speed[sl].mean(), div[sl].mean(), curl[sl].mean(), jit[sl].mean()
    bits = [f"speed {s:.2f}%W/frame"]
    if abs(d) > 0.05: bits.append('zooming IN' if d > 0 else 'zooming OUT')
    if abs(c) > 0.05: bits.append('spinning CW' if c > 0 else 'spinning CCW')
    if abs(tx[sl].mean()) > 0.1 or abs(ty[sl].mean()) > 0.1:
        ang = math.degrees(math.atan2(-ty[sl].mean(), tx[sl].mean())); bits.append(f"drifting {ang:.0f} deg")
    if j > 0.25: bits.append(f"SHAKE {j:.2f}")
    return ', '.join(bits)

seg = max(1, int(fps))  # per-second motion log
log = [f"{t[i]:6.2f}s  {describe(i, min(n, i + seg))}  | bright {bright[i:i+seg].mean():.2f}" for i in range(0, n, seg)]

# ---------- visuals ----------
def flow_vis(fl):
    if fl is None: return np.zeros((H, W, 3), np.uint8)
    mag, ang = cv2.cartToPolar(fl[..., 0], fl[..., 1])
    hsv = np.zeros((H, W, 3), np.uint8); hsv[..., 0] = ang * 90 / np.pi; hsv[..., 1] = 255
    hsv[..., 2] = np.clip(mag * 255 / (np.percentile(mag, 99) + 1e-3), 0, 255)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

def label(img, txt):
    cv2.putText(img, txt, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 3); cv2.putText(img, txt, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    return img

L = a.strip_len
peaks = []
order = np.argsort(speed + jit + np.abs(dB) * 20)[::-1]
for i in order:
    if all(abs(i - p) > fps for p in peaks) and L <= i < n - L: peaks.append(int(i))
    if len(peaks) >= a.strips // 2: break
even = [int(x) for x in np.linspace(L, n - L - 1, a.strips - len(peaks))]
strips = []
for k, c in enumerate(sorted(set(peaks + even))):
    i0 = c - L // 2
    row1 = [label(frames[i].copy(), f"{t[i]:.3f}s") for i in range(i0, i0 + L)]
    row2 = [flow_vis(flows[i]) for i in range(i0, i0 + L)]
    trail = np.max(np.stack(frames[i0:i0 + L]), axis=0); row1.append(label(trail, 'trail (max)'))
    avg = np.mean(np.stack(frames[i0:i0 + L]).astype(np.float32), axis=0).astype(np.uint8); row2.append(label(avg, 'blur (avg)'))
    img = np.vstack([np.hstack(row1), np.hstack(row2)])
    pth = os.path.join(out, f"strip_{k:02d}_{t[c]:07.3f}s.jpg"); cv2.imwrite(pth, img, [cv2.IMWRITE_JPEG_QUALITY, 88]); strips.append(pth)

# timeline graph
GW, GH = 1600, 120
def plot(sig, col, title):
    g = np.zeros((GH, GW, 3), np.uint8)
    v = (sig - sig.min()) / (np.ptp(sig) + 1e-9)
    pts = np.stack([np.linspace(0, GW - 1, n), (GH - 6) - v * (GH - 20)], 1).astype(np.int32)
    cv2.polylines(g, [pts], False, col, 1, cv2.LINE_AA)
    for ft in flashes: x = int((ft - t[0]) / (t[-1] - t[0] + 1e-9) * (GW - 1)); cv2.line(g, (x, 0), (x, 8), (255, 255, 255), 1)
    return label(g, title)
huestrip = np.zeros((40, GW, 3), np.uint8)
for x in range(GW):
    i = min(n - 1, int(x / GW * n)); huestrip[:, x] = cv2.resize(frames[i], (1, 1), interpolation=cv2.INTER_AREA)[0, 0] * 1.6
thumbs = np.hstack([cv2.resize(frames[int(i)], (GW // 16, int(H * GW / 16 / W))) for i in np.linspace(0, n - 1, 16)])
graph = np.vstack([thumbs, label(huestrip.clip(0, 255).astype(np.uint8), 'average colour'), plot(speed, (80, 220, 255), 'motion speed'),
                   plot(jit, (60, 60, 255), 'shake'), plot(div, (120, 255, 120), 'zoom (+in / -out)'), plot(bright, (255, 255, 255), 'brightness (ticks = flashes)')])
cv2.imwrite(os.path.join(out, 'timeline.jpg'), graph, [cv2.IMWRITE_JPEG_QUALITY, 90])

rep = {'clip': a.clip, 'fps': fps, 'frames_analysed': n, 'seconds': round(n / fps, 3), 'tempo_candidates_bpm': tempo, 'house_tempo_bpm': house,
       'flashes_s': flashes, 'cuts_s': cuts, 'avg_speed_pctW_per_frame': round(float(speed.mean()), 3), 'avg_shake': round(float(jit.mean()), 3),
       'palette_per_half_second': palette, 'strips': strips}
json.dump(rep, open(os.path.join(out, 'report.json'), 'w'), indent=1)
with open(os.path.join(out, 'report.md'), 'w') as f:
    f.write(f"# Motion report: {os.path.basename(a.clip)}\n\n{n} frames @ {fps:.2f} fps ({n / fps:.2f} s)\n\n")
    f.write(f"- Tempo candidates: {', '.join(f'{b:.2f}' for b in tempo)} BPM (house reading: {house})\n- Flashes ({len(flashes)}): {flashes[:40]}\n- Cuts ({len(cuts)}): {cuts[:40]}\n")
    f.write(f"- Avg speed {speed.mean():.2f}% of width per frame; avg shake {jit.mean():.2f}\n\n## Per-second motion\n```\n" + '\n'.join(log) + "\n```\n")
print(os.path.join(out, 'report.md'))
