#!/usr/bin/env python3
"""reel-director: analyze reference edits and render talking-head reels in that style.

Commands
  analyze REF.mp4                 measure cuts, zooms, flashes, SFX hits, music bed -> edit_map.md
  sfx [--out DIR]                 synthesize the SFX kit (shutter, whoosh, boom, tick, riser, swoosh)
  stretch RAW.mp4                 find the moment(s) the speaker stretches their arms wide (pose)
  edit RAW.mp4 [options]          full edit: jump cuts, punch-ins, captions, SFX, flash hook
  flash RAW.mp4 --at 3.2          flash hook only, applied to an otherwise untouched clip

Every default below is measured from the reference reel (see references/reference-breakdown.md).
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile, wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("REEL_CACHE", Path.home() / ".cache" / "reel-director"))
MODELS = {
    "seg": ("selfie_multiclass_256x256.tflite",
            "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"),
    "pose": ("pose_landmarker_lite.task",
             "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"),
}
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "/Library/Fonts/Inter-Bold.otf", str(Path.home() / "Library/Fonts/Inter-Bold.otf"),
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_HEAVY = ["/usr/share/fonts/opentype/inter/Inter-Black.otf", "/Library/Fonts/Inter-Black.otf",
              str(Path.home() / "Library/Fonts/Inter-Black.otf")]
W, H, FPS, SR = 1080, 1920, 30, 48000
FL_BACK = 0.29  # flash -> cut back to wide (s)


def log(*a):
    print("[reel]", *a, file=sys.stderr, flush=True)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def model(name):
    fn, url = MODELS[name]
    p = CACHE / fn
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        log("downloading", fn)
        run(["curl", "-sSfL", "-o", str(p), url])
    return str(p)


def font(heavy=False, override=None):
    if override:
        return override
    for f in (FONT_HEAVY if heavy else []) + FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    sys.exit("no bold font found; pass --font /path/to/Bold.ttf")


# ---------------------------------------------------------------- audio io
def read_wav(p):
    with wave.open(str(p)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return a.reshape(-1, w.getnchannels()).mean(1), w.getframerate()


def write_wav(p, a, sr=SR):
    a = np.clip(a, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def db(x):
    return 10 ** (x / 20)


# ---------------------------------------------------------------- SFX kit (procedural, royalty-free)
def _bp_noise(n, lo, hi, sr=SR, rng=None):
    rng = rng or np.random.default_rng(7)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / sr)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n)
    return x / (np.abs(x).max() + 1e-9)


def synth_kit(sr=SR):
    rng = np.random.default_rng(11)
    t = lambda d: np.arange(int(d * sr)) / sr
    kit = {}
    # shutter: two mechanical clicks (curtain open/close) 55 ms apart + body thump
    d = 0.22; x = np.zeros(int(d * sr))
    for off, g in ((0.0, 1.0), (0.055, 0.8)):
        n = int(0.012 * sr); i = int(off * sr)
        click = _bp_noise(n, 2500, 12000, sr, rng) * np.exp(-np.linspace(0, 9, n))
        x[i:i + n] += g * click
    tt = t(d); x += 0.35 * np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 40)
    kit["shutter"] = x / np.abs(x).max() * 0.9
    # flash pop: bright transient + short high sizzle (the camera flash "fsst")
    d = 0.35; tt = t(d)
    sizzle = _bp_noise(len(tt), 4000, 14000, sr, rng) * np.exp(-tt * 14)
    kit["flash"] = (0.7 * sizzle + 0.3 * np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 60)) * 0.9
    # boom / impact: pitch-dropping sine 90->38 Hz + noise transient
    d = 1.2; tt = t(d)
    f = 38 + 52 * np.exp(-tt * 9)
    body = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 3.2)
    trans = _bp_noise(len(tt), 60, 3000, sr, rng) * np.exp(-tt * 45)
    kit["boom"] = (0.85 * body + 0.35 * trans) / 1.1
    # whoosh: band-noise with swept band and swell envelope (300 ms)
    d = 0.32; n = int(d * sr); tt = t(d)
    env = np.sin(np.pi * tt / d) ** 2
    a = _bp_noise(n, 400, 2500, sr, rng); b = _bp_noise(n, 2500, 9000, sr, rng)
    mix = (1 - tt / d) * a + (tt / d) * b
    kit["whoosh"] = mix * env * 0.8
    # swoosh-out (reverse of whoosh, used on zoom-outs)
    kit["swoosh"] = kit["whoosh"][::-1].copy()
    # tick: caption / small punch accent
    d = 0.05; tt = t(d)
    kit["tick"] = np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 120) * 0.6
    # riser: 1.2 s rising noise into a hit
    d = 1.2; n = int(d * sr); tt = t(d)
    r = _bp_noise(n, 800, 10000, sr, rng) * (tt / d) ** 2.5
    kit["riser"] = r * 0.6
    # glitch for comment floods / overlays
    d = 0.18; n = int(d * sr)
    g = np.sign(np.sin(2 * np.pi * 90 * t(d))) * (rng.random(n) > 0.4) * 0.25
    kit["glitch"] = g * np.exp(-t(d) * 12)
    return kit


def cmd_sfx(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for k, v in synth_kit().items():
        write_wav(out / f"{k}.wav", v)
    log("wrote", ", ".join(sorted(synth_kit())), "->", out)


# ---------------------------------------------------------------- analysis
def cmd_analyze(a):
    import cv2, librosa
    out = Path(a.out or Path(a.src).with_suffix("")); out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(a.src); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    orb = cv2.ORB_create(600); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    prev = None; rows = []; i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(f, (360, 640)), cv2.COLOR_BGR2GRAY)
        hist = cv2.calcHist([g], [0], None, [32], [0, 256]).ravel(); hist /= hist.sum()
        kp, des = orb.detectAndCompute(g, None)
        s = 1.0; rot = tx = ty = 0.0; cut = 0.0
        if prev is not None:
            cut = float(0.5 * np.abs(hist - prev[0]).sum())
            if des is not None and prev[1] is not None and len(kp) > 10:
                m = bf.match(prev[1], des)
                if len(m) > 15:
                    p0 = np.float32([prev[2][x.queryIdx].pt for x in m]); p1 = np.float32([kp[x.trainIdx].pt for x in m])
                    M, _ = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC)
                    if M is not None:
                        s = float(np.hypot(M[0, 0], M[1, 0])); rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
                        tx, ty = float(M[0, 2]), float(M[1, 2])
        rows.append(dict(t=round(i / fps, 3), luma=round(float(g.mean()), 1), cut=round(cut, 3), s=round(s, 4),
                         rot=round(rot, 2), tx=round(tx, 1), ty=round(ty, 1)))
        prev = (hist, des, kp); i += 1
    json.dump(rows, open(out / "motion.json", "w"))
    # audio
    wav = out / "a22.wav"; run(["ffmpeg", "-y", "-v", "error", "-i", a.src, "-ac", "1", "-ar", "22050", str(wav)])
    y, sr = librosa.load(str(wav), sr=None); hop = 256
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); fq = librosa.fft_frequencies(sr=sr, n_fft=1024)
    tt = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=hop)
    band = lambda lo, hi: 20 * np.log10(S[(fq >= lo) & (fq < hi)].mean(0) + 1e-9)
    sub, hi = band(20, 120), band(5000, 11000); flat = librosa.feature.spectral_flatness(S=S)[0]
    on = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S), sr=sr, hop_length=hop)
    pk = librosa.util.peak_pick(on, pre_max=8, post_max=8, pre_avg=20, post_avg=20, delta=on.std() * 1.6, wait=10)
    ev = []
    for p in pk:
        w = slice(max(p - 4, 0), p + 6); base = slice(max(p - 40, 0), p + 1)
        hj = float(hi[w].max() - np.median(hi[base])); sj = float(sub[w].max() - np.median(sub[base]))
        kind = (["whoosh/shutter"] if hj > 12 and flat[w].max() > 0.05 else []) + (["boom"] if sj > 10 else [])
        if not kind:
            continue
        k = int(tt[p] * fps); vis = set()
        for x in rows[max(k - 3, 0):k + 4]:
            j = int(round(x["t"] * fps))
            if x["cut"] > 0.25: vis.add("cut")
            if abs(x["s"] - 1) > 0.01: vis.add("zoom")
            if j > 0 and abs(x["luma"] - rows[j - 1]["luma"]) > 8: vis.add("flash")
        ev.append(dict(t=round(float(tt[p]), 2), kind="+".join(kind), hi=round(hj, 1), sub=round(sj, 1), vis=sorted(vis)))
    json.dump(ev, open(out / "sfx.json", "w"))
    # report
    edits = []
    for x in rows:
        if x["cut"] > 0.25 or abs(x["s"] - 1) > 0.08:
            if not edits or x["t"] - edits[-1] > 0.2: edits.append(x["t"])
    dur = rows[-1]["t"]; gaps = np.diff(edits) if len(edits) > 1 else np.array([dur])
    strobes = [x["t"] for k, x in enumerate(rows[2:], 2)
               if (x["luma"] - rows[k - 1]["luma"]) * (rows[k - 1]["luma"] - rows[k - 2]["luma"]) < -40]
    synced = [e for e in ev if e["vis"]]
    L = [f"# Edit map: {Path(a.src).name}", "",
         f"- duration {dur:.1f}s @ {fps:.0f}fps",
         f"- edits (cuts + punch zooms): {len(edits)} = {len(edits) / (dur / 60):.1f}/min; median shot {np.median(gaps):.2f}s (p25 {np.percentile(gaps, 25):.2f}, p75 {np.percentile(gaps, 75):.2f})",
         f"- SFX transients: {len(ev)}; {len(synced)} land within 3 frames of a cut/zoom/flash ({100 * len(synced) / max(len(ev), 1):.0f}%)",
         f"- strobe frames (alternating brightness): {', '.join(f'{s:.2f}' for s in strobes[:20]) or 'none'}", "",
         "## Music bed (sub-bass dB median per 5 s; drops = music pulled)", "",
         " ".join(f"{s0}s:{np.median(sub[(tt >= s0) & (tt < s0 + 5)]):.0f}" for s0 in range(0, int(dur), 5)), "",
         "## Audio hits synced to picture", ""]
    L += [f"- {e['t']:7.2f}s  {e['kind']:<20} hi+{e['hi']:<5} sub+{e['sub']:<5} -> {', '.join(e['vis'])}" for e in synced]
    (out / "edit_map.md").write_text("\n".join(L) + "\n")
    log("wrote", out / "edit_map.md")


# ---------------------------------------------------------------- pose / stretch
def pose_track(src, step=2):
    """Returns times, landmarks[N,33,3] (x,y,vis normalized) sampled every `step` frames."""
    import cv2, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model("pose")), running_mode=vision.RunningMode.VIDEO))
    cap = cv2.VideoCapture(str(src)); fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    ts, lms = [], []; i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0:
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(cv2.resize(f, (360, 640)), cv2.COLOR_BGR2RGB))
            r = det.detect_for_video(img, int(i * 1000 / fps))
            if r.pose_landmarks:
                lms.append([(p.x, p.y, p.visibility) for p in r.pose_landmarks[0]])
            else:
                lms.append([(np.nan, np.nan, 0)] * 33)
            ts.append(i / fps)
        i += 1
    det.close()
    return np.array(ts), np.array(lms, dtype=float)


def stretch_curve(ts, L):
    """Arm-span / shoulder-width. A full T-pose / arms-wide stretch is ~3.5-4.5; arms down ~1.2."""
    sh = np.hypot(*(L[:, 11, :2] - L[:, 12, :2]).T)
    span = np.hypot(*(L[:, 15, :2] - L[:, 16, :2]).T)
    up = np.nanmean(L[:, [11, 12], 1], 1) - np.nanmean(L[:, [15, 16], 1], 1)  # wrists above shoulders > 0
    v = span / np.maximum(sh, 1e-3)
    v = np.where(np.isfinite(v), v, 0)
    k = np.ones(3) / 3
    return np.convolve(v, k, "same"), np.nan_to_num(up)


def find_stretches(ts, L, thresh=2.6):
    v, up = stretch_curve(ts, L)
    peaks = []
    for i in range(1, len(v) - 1):
        if v[i] >= thresh and v[i] >= v[i - 1] and v[i] >= v[i + 1]:
            if peaks and ts[i] - peaks[-1][0] < 1.0:
                if v[i] > peaks[-1][1]: peaks[-1] = (ts[i], v[i], up[i])
            else:
                peaks.append((ts[i], v[i], up[i]))
    return sorted(peaks, key=lambda p: -p[1]), v


def cmd_stretch(a):
    ts, L = pose_track(a.src)
    peaks, v = find_stretches(ts, L, a.thresh)
    if not peaks:
        print(f"no stretch found (max span ratio {v.max():.2f}); lower --thresh or pass --flash-at manually")
    for t, s, up in peaks[:5]:
        print(f"{t:6.2f}s  span/shoulders={s:.2f}  {'arms raised' if up > 0 else 'arms wide'}")


# ---------------------------------------------------------------- transcription
def transcribe(wav, lang=None, size="small"):
    from faster_whisper import WhisperModel
    a, sr = read_wav(wav)
    if sr != 16000:
        a = np.interp(np.arange(0, len(a), sr / 16000), np.arange(len(a)), a).astype(np.float32)
    m = WhisperModel(size, device="cpu", compute_type="int8")
    segs, info = m.transcribe(a, language=lang, word_timestamps=True, vad_filter=True)
    words = []
    for s in segs:
        for w in s.words:
            words.append(dict(w=w.word.strip(), s=float(w.start), e=float(w.end)))
    log(f"transcribed {len(words)} words ({info.language})")
    return words


# ---------------------------------------------------------------- planning
def plan_cuts(words, dur, gap=0.35, pad=0.08, protect=()):
    """Keep speech, remove silences > gap. Protect windows (src times) are never cut."""
    if not words:
        return [(0.0, dur)]
    keep = [[max(words[0]["s"] - pad, 0), words[0]["e"] + pad]]
    for w in words[1:]:
        if w["s"] - keep[-1][1] > gap - 2 * pad:
            keep.append([max(w["s"] - pad, 0), w["e"] + pad])
        else:
            keep[-1][1] = w["e"] + pad
    keep[-1][1] = min(keep[-1][1] + 0.25, dur)
    for a, b in protect:
        keep.append([max(a, 0), min(b, dur)])
    keep.sort(); merged = [keep[0]]
    for s, e in keep[1:]:
        if s <= merged[-1][1] + 0.02: merged[-1][1] = max(merged[-1][1], e)
        else: merged.append([s, e])
    return [(round(s, 3), round(e, 3)) for s, e in merged]


def src_to_out(t, segs):
    acc = 0.0
    for s, e in segs:
        if s <= t <= e: return acc + t - s
        acc += e - s
    return None


def plan_shots(words_out, segs_out, dur, seed=3):
    """Framing per shot. Alternates WIDE (1.0) and MEDIUM (1.35) at sentence/clause ends and at
    jump cuts; TIGHT (1.6) on emphasis. Target median shot 1.5s, never > 3.2s on one framing."""
    bounds = set(round(b, 3) for b in segs_out)
    for i, w in enumerate(words_out[:-1]):
        if w["w"][-1:] in ".?!,:;" : bounds.add(round(words_out[i + 1]["s"] - 0.03, 3))
    bounds = sorted(b for b in bounds if 0.4 < b < dur - 0.4)
    pts = [0.0]
    for b in bounds:
        if b - pts[-1] >= 0.9: pts.append(b)
    i = 0
    while i < len(pts):  # split long shots
        nxt = pts[i + 1] if i + 1 < len(pts) else dur
        if nxt - pts[i] > 3.2: pts.insert(i + 1, pts[i] + (nxt - pts[i]) / 2)
        else: i += 1
    rng = np.random.default_rng(seed); shots = []; last = None
    for k, t0 in enumerate(pts):
        t1 = pts[k + 1] if k + 1 < len(pts) else dur
        opts = [1.0, 1.35] if last != 1.0 else [1.35, 1.35, 1.6]
        z = 1.0 if k == 0 else (1.0 if last and last > 1.0 and rng.random() < 0.75 else rng.choice([o for o in opts if o != last] or opts))
        eased = k > 0 and rng.random() < 0.22  # ~1 in 5 framing changes is an 8-frame push instead of a snap
        shots.append(dict(t0=round(t0, 3), t1=round(t1, 3), z=float(z), eased=bool(eased)))
        last = z
    return shots


def caption_chunks(words_out, maxw=3, maxchars=16):
    chunks, cur = [], []
    for w in words_out:
        cur.append(w)
        txt = " ".join(x["w"] for x in cur)
        if len(cur) >= maxw or len(txt) >= maxchars or w["w"][-1:] in ".?!,":
            chunks.append(dict(text=txt, s=cur[0]["s"], e=cur[-1]["e"])); cur = []
    if cur: chunks.append(dict(text=" ".join(x["w"] for x in cur), s=cur[0]["s"], e=cur[-1]["e"]))
    for i in range(len(chunks) - 1):  # hold until next chunk (no flicker)
        if chunks[i + 1]["s"] - chunks[i]["e"] < 0.6: chunks[i]["e"] = chunks[i + 1]["s"]
    return chunks


# ---------------------------------------------------------------- rendering helpers
class TextCache:
    def __init__(self, fontpath, size, heavy_path=None):
        from PIL import ImageFont
        self.f = ImageFont.truetype(fontpath, size); self.cache = {}
        self.heavy = heavy_path

    def sprite(self, text, size=None, fontpath=None, shadow=True):
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
        key = (text, size, fontpath)
        if key in self.cache: return self.cache[key]
        f = self.f if size is None else ImageFont.truetype(fontpath or self.heavy, size)
        l, t, r, b = f.getbbox(text); pad = int(f.size * 0.4)
        im = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
        if shadow:
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((pad - l, pad - t + max(2, f.size // 18)), text, font=f, fill=(0, 0, 0, 150))
            im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(max(2, f.size // 14))))
        ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=(255, 255, 255, 255))
        arr = np.array(im).astype(np.float32) / 255
        self.cache[key] = arr
        return arr


def blit(frame, rgba, cx, cy, scale=1.0, alpha=1.0, blur=0):
    import cv2
    spr = rgba
    if scale != 1.0:
        spr = cv2.resize(spr, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    if blur > 0:
        k = int(blur) * 2 + 1; spr = cv2.GaussianBlur(spr, (1, k), 0)
    h, w = spr.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + w, frame.shape[1]), min(y0 + h, frame.shape[0])
    if fx0 >= fx1 or fy0 >= fy1: return
    s = spr[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
    a = s[..., 3:4] * alpha
    roi = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    frame[fy0:fy1, fx0:fx1] = (roi * (1 - a) + s[..., [2, 1, 0]] * 255 * a).astype(np.uint8)


def ease(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3


def vignette_mask(strength=0.55):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.46) / (H / 2)) ** 2)
    return (1 - strength * np.clip(d - 0.55, 0, 1) ** 1.6)[..., None].astype(np.float32)


# ---------------------------------------------------------------- the edit
def prep(src, work):
    proxy = work / "proxy.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
         "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9", "-ar", str(SR), "-ac", "1", str(proxy)])
    wav = work / "voice.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(proxy), "-ac", "1", "-ar", str(SR), str(wav)])
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(proxy)]))
    return proxy, wav, dur


def build_audio(voice, sr, segs, dur_out, events, kit, music=None, music_from=0.0, vacuum=None):
    out = np.zeros(int(dur_out * sr) + sr)
    pos = 0; xf = int(0.008 * sr)
    for s, e in segs:  # concatenate with 8 ms crossfades to kill clicks at jump cuts
        piece = voice[int(s * sr):int(e * sr)].copy()
        if len(piece) > 2 * xf:
            piece[:xf] *= np.linspace(0, 1, xf); piece[-xf:] *= np.linspace(1, 0, xf)
        out[pos:pos + len(piece)] += piece; pos += len(piece)
    if vacuum:  # the reference drops the room to near-silence right before the flash
        a, b = int(vacuum[0] * sr), int(vacuum[1] * sr); r = int(0.06 * sr)
        env = np.ones(len(out)); env[a:b] = db(-30)
        env[max(a - r, 0):a] = np.linspace(1, db(-30), a - max(a - r, 0))
        out *= env
    for t, name, gain in events:
        x = kit[name] * db(gain); i = int(t * sr)
        if i < 0: x = x[-i:]; i = 0
        out[i:i + len(x)] += x[:len(out) - i]
    if music:
        m, msr = read_wav(music)
        if msr != sr: m = np.interp(np.arange(0, len(m), msr / sr), np.arange(len(m)), m)
        i0 = int(music_from * sr); n = len(out) - i0
        m = np.tile(m, n // len(m) + 1)[:n] * db(-21)
        # sidechain duck under voice
        env = np.abs(out[i0:]); k = int(0.15 * sr)
        env = np.convolve(env, np.ones(k) / k, "same"); duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
        m[:int(0.02 * sr)] *= np.linspace(0, 1, int(0.02 * sr))
        out[i0:] += m * duck
    peak = np.abs(out).max()
    return out / peak * 0.95 if peak > 0.98 else out


def render(a, flash_only=False):
    import cv2, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    work = Path(tempfile.mkdtemp(prefix="reel_"))
    proxy, wavp, dur = prep(a.src, work)
    voice, sr = read_wav(wavp)
    log(f"source {dur:.1f}s")

    # pose -> face centre track + stretch detection
    ts, L = pose_track(proxy, step=2)
    nose = L[:, 0, :2]
    for j in range(2):
        col = nose[:, j]; ok = np.isfinite(col)
        nose[:, j] = np.interp(ts, ts[ok], col[ok]) if ok.any() else 0.5
    k = 9; nose = np.stack([np.convolve(np.pad(nose[:, j], k // 2, mode="edge"), np.ones(k) / k, "valid") for j in range(2)], 1)
    face_at = lambda t: (float(np.interp(t, ts, nose[:, 0])), float(np.interp(t, ts, nose[:, 1])))

    flash_src = a.flash_at
    if flash_src is None and not a.no_flash:
        peaks, _ = find_stretches(ts, L, a.thresh)
        if peaks:
            flash_src = float(peaks[0][0]); log(f"arm stretch detected at {flash_src:.2f}s (span ratio {peaks[0][1]:.2f})")
        else:
            log("no arm stretch detected; flash skipped (use --flash-at SECONDS)")

    # transcript + cut plan
    if flash_only:
        words = transcribe(wavp, a.lang, a.whisper) if a.captions else []
        segs = [(0.0, dur)]
    else:
        words = transcribe(wavp, a.lang, a.whisper)
        protect = [(flash_src - 1.0, flash_src + 0.8)] if flash_src is not None else []
        segs = plan_cuts(words, dur, gap=a.gap, protect=protect)
    dur_out = sum(e - s for s, e in segs)
    seg_out = []; acc = 0
    for s, e in segs: seg_out.append(acc); acc += e - s
    words_out = []
    for w in words:
        t = src_to_out(w["s"], segs); te = src_to_out(w["e"], segs)
        if t is not None: words_out.append(dict(w=w["w"], s=t, e=te if te is not None else t + 0.2))
    F = src_to_out(flash_src, segs) if flash_src is not None else None
    log(f"cut {dur:.1f}s -> {dur_out:.1f}s in {len(segs)} pieces" + (f"; flash at {F:.2f}s out" if F is not None else ""))

    shots = [dict(t0=0, t1=dur_out, z=1.0, eased=False)] if flash_only else plan_shots(words_out, seg_out[1:], dur_out)
    if F is not None and not flash_only:
        tb = F + FL_BACK
        k = next((i for i, s_ in enumerate(shots) if s_["t0"] <= tb < s_["t1"]), None)
        if k is not None:
            cur = shots[k]
            if tb - cur["t0"] > 0.05:
                shots.insert(k + 1, dict(cur, t0=round(tb, 3))); cur["t1"] = round(tb, 3); k += 1
            shots[k].update(z=1.0, eased=False)
            if k + 1 < len(shots) and shots[k + 1]["z"] == 1.0: shots[k + 1]["z"] = 1.35
    caps = caption_chunks(words_out) if (a.captions and words_out) else []

    # flash choreography (seconds relative to F), measured from the reference hook (12.62-13.38 s @24fps)
    FL = dict(punch=-0.50, punch_z=1.30, strobe=[0.0, 0.083, 0.167, 0.25], back=FL_BACK, after_z=1.0, vac=(-0.42, -0.02))
    title_words = (a.title or "").split()

    # SFX events on the output timeline
    events = []
    if not flash_only:
        for k, sh in enumerate(shots[1:], 1):
            prev = shots[k - 1]["z"]
            if F is not None and F + FL["punch"] - 0.15 <= sh["t0"] <= F + FL["back"] + 0.15: continue
            if sh["eased"]: events.append((sh["t0"] - 0.05, "whoosh", -14))
            elif sh["z"] > prev: events.append((sh["t0"] - 0.02, "whoosh", -20))
            elif sh["z"] < prev: events.append((sh["t0"] - 0.02, "swoosh", -21))
    if F is not None:
        events += [(F + FL["punch"] - 0.30, "whoosh", -10), (F - 0.005, "shutter", -2), (F, "flash", -6),
                   (F, "boom", -4), (F + FL["back"] - 0.04, "swoosh", -14)]
        if a.title: events.append((F - 0.75 - 1.1, "riser", -16))
    kit = synth_kit(sr)
    vac = (F + FL["vac"][0], F + FL["vac"][1]) if (F is not None and a.vacuum) else None
    audio = build_audio(voice, sr, segs, dur_out, events, kit, a.music, (F if F is not None else 0) if a.music_after_flash else 0, vac)
    write_wav(work / "mix.wav", audio[:int(dur_out * sr)], sr)

    # segmenter for silhouettes (only needed around the flash)
    seg = None
    if F is not None:
        seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=model("seg")), output_category_mask=True))

    capt = TextCache(font(False, a.font), int(H * 0.034), font(True, a.font))
    vig = vignette_mask(0.55 if a.vignette else 0)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", str(work / "mix.wav"), "-c:v", "libx264", "-preset", "medium",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", str(a.out)], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(str(proxy)); src_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cache_idx, cache_frame = -1, None

    def get_src(t):
        nonlocal cache_idx, cache_frame
        idx = min(int(round(t * FPS)), src_frames - 1)
        if idx != cache_idx:
            if idx != cache_idx + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, fr = cap.read()
            if ok: cache_frame = fr
            cache_idx = idx
        return cache_frame

    def out_to_src(t):
        for (s, e), o in zip(segs, seg_out):
            if t < o + (e - s): return s + (t - o)
        return segs[-1][1] - 1 / FPS

    nfr = int(dur_out * FPS); strobe_frames = set()
    if F is not None:
        strobe_frames = {int(round((F + d) * FPS)) for d in FL["strobe"]}
    for fi in range(nfr):
        t = fi / FPS; st = out_to_src(t); fr = get_src(st)
        # framing
        sh = next((s for s in shots if s["t0"] <= t < s["t1"]), shots[-1])
        z = sh["z"]
        if sh["eased"]:
            k = shots.index(sh); pz = shots[k - 1]["z"] if k else 1.0
            z = pz + (z - pz) * ease((t - sh["t0"]) / 0.33)
        bright = 1.0
        if F is not None and F + FL["punch"] <= t < F + FL["back"]:
            z = FL["punch_z"]; bright = 1.12  # reference: +20% luma on the punch
        fx, fy = face_at(st)
        cx = W / 2 + (fx * W - W / 2) * min(1, (z - 1) / 0.35)  # centre drifts toward the face as we push in
        cy = H / 2 + (fy * H + H * 0.12 - H / 2) * min(1, (z - 1) / 0.35)
        if z != 1.0:
            hw, hh = W / (2 * z), H / (2 * z)
            cx = min(max(cx, hw), W - hw); cy = min(max(cy, hh), H - hh)
            M = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
            img = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        else:
            img = fr.copy(); M = np.float32([[1, 0, 0], [0, 1, 0]])
        # grade: light contrast + vignette (reference look)
        imgf = img.astype(np.float32)
        if a.vignette:
            imgf = (imgf - 128) * 1.06 + 128 + 2
            imgf *= vig
        imgf *= bright
        img = np.clip(imgf, 0, 255).astype(np.uint8)
        # white body-silhouette strobe
        if fi in strobe_frames and seg is not None:
            n = sorted(strobe_frames).index(fi)
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))).category_mask.numpy_view()
            mask = (m > 0).astype(np.float32)
            mask = cv2.GaussianBlur(mask, (0, 0), 1.2)
            # afterimage: each hit is slightly larger and offset, like the reference
            s = 1.0 + 0.025 * n; ox, oy = 14 * (n % 2 * 2 - 1), -10 * n
            Ms = np.float32([[s, 0, (1 - s) * W / 2 + ox], [0, s, (1 - s) * H / 2 + oy]])
            mask = cv2.warpAffine(mask, Ms, (W, H))[..., None]
            img = (img * (1 - mask) + 255 * mask).astype(np.uint8)
            if n == 0:  # the first hit also blooms the frame
                img = cv2.addWeighted(img, 0.75, np.full_like(img, 255), 0.25, 0)
        # title (hook text): word 1 pops, last word rises from below with motion blur (ref 0:11.9-0:12.6)
        if F is not None and title_words and F - 0.75 <= t < F + FL["back"]:
            t0 = F - 0.75
            head = " ".join(title_words[:-1]); last = title_words[-1]
            if head and t >= t0:
                p = ease((t - t0) / 0.12)
                blit(img, capt.sprite(head, int(H * 0.05), font(True, a.font)), W * 0.30, H * 0.15, 0.85 + 0.15 * p, p)
            t1 = t0 + 0.30
            if t >= t1:
                p = ease((t - t1) / 0.3)
                blit(img, capt.sprite(last, int(H * 0.085), font(True, a.font)), W * 0.5, H * (0.40 + 0.06 * (1 - p)),
                     1.0, p, blur=(1 - p) * 18)
        # captions (2-3 words, Inter Bold white, y=71%, 2-frame pop) - hidden while the hook title is up
        hide = F is not None and title_words and F - 0.75 <= t < F + FL["back"] + 0.1
        if caps and not hide:
            c = next((c for c in caps if c["s"] <= t < c["e"]), None)
            if c:
                p = ease((t - c["s"]) / (2 / FPS))
                blit(img, capt.sprite(c["text"]), W / 2, H * 0.71, 0.92 + 0.08 * p, 1.0)
        enc.stdin.write(img.tobytes())
        if fi % 300 == 0: log(f"frame {fi}/{nfr}")
    enc.stdin.close(); enc.wait()
    if seg is not None: seg.close()
    plan = dict(segments=segs, shots=shots, flash_src=flash_src, flash_out=F, sfx=events, captions=caps)
    Path(str(a.out) + ".plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    shutil.rmtree(work, ignore_errors=True)
    log("done ->", a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("analyze"); x.add_argument("src"); x.add_argument("--out")
    x = sp.add_parser("sfx"); x.add_argument("--out", default="sfx_kit")
    x = sp.add_parser("stretch"); x.add_argument("src"); x.add_argument("--thresh", type=float, default=2.6)
    for name in ("edit", "flash"):
        x = sp.add_parser(name); x.add_argument("src"); x.add_argument("--out", required=True)
        x.add_argument("--flash-at", type=float, help="source seconds of the arm stretch (auto-detected if omitted)")
        x.add_argument("--no-flash", action="store_true")
        x.add_argument("--thresh", type=float, default=2.6, help="arm-span/shoulder ratio that counts as a stretch")
        x.add_argument("--title", help='hook title, e.g. "Aura Miami" (last word rises big)')
        x.add_argument("--music", help="music bed wav (enters at the flash by default)")
        x.add_argument("--music-after-flash", action=argparse.BooleanOptionalAction, default=True)
        x.add_argument("--vacuum", action=argparse.BooleanOptionalAction, default=True, help="audio dropout before the flash")
        x.add_argument("--captions", action=argparse.BooleanOptionalAction, default=(name == "edit"))
        x.add_argument("--vignette", action=argparse.BooleanOptionalAction, default=True)
        x.add_argument("--gap", type=float, default=0.35, help="silences longer than this are cut")
        x.add_argument("--lang", help="force language (en, fr, ...)")
        x.add_argument("--whisper", default="small")
        x.add_argument("--font")
    a = p.parse_args()
    if a.cmd == "analyze": cmd_analyze(a)
    elif a.cmd == "sfx": cmd_sfx(a)
    elif a.cmd == "stretch": cmd_stretch(a)
    else: render(a, flash_only=(a.cmd == "flash"))


if __name__ == "__main__":
    main()
