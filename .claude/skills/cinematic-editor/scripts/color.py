#!/usr/bin/env python3
"""color.py: measured color correction + creative grading for short-form video.

  python3 color.py analyze IN.mp4 [--json out.json]        # per-shot scopes stats, issues, skin hue, HDR/profile
  python3 color.py scopes  IN.mp4 --at 3.2 --out scopes.png  # waveform + vectorscope (skin line) + parade + histogram
  python3 color.py grade   IN.mp4 OUT.mp4 --preset luxury [--intensity 0.85] [--no-correct] [--match-ref 4.0]
  python3 color.py qc      OUT.mp4 [--ref IN.mp4]           # clipping, crush, skin hue, saturation, shot consistency
  python3 color.py list                                     # presets

Pipeline (the order colorists use): tone-map HDR -> CORRECT per shot (exposure, black/white points, white balance,
skin hue sanity) -> MATCH shots to common targets -> LOOK (contrast curve, roll-off, fade, split tone, saturation,
hue-vs-sat, skin protection) baked into ONE 33^3 .cube per shot -> FINISH (halation, bloom, vignette, grain) -> QC.
Everything is measured from the footage; presets are starting points that the measurements adapt.
"""
import argparse, json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np


def _ffpath(p):   # Windows-safe path inside an FFmpeg filter (see medialib.ffpath)
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from medialib import ffpath; return ffpath(p)

HERE = Path(__file__).resolve().parent
PRESETS = HERE.parent / "presets/color-presets.json"
SKIN_ANGLE = 123.0          # vectorscope skin (I) line, degrees from +Cb (NTSC/Rec.709 graticule convention)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"failed: {' '.join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}")
    return r.stdout


def probe(src):
    js = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(src)]))
    v = next(s for s in js["streams"] if s["codec_type"] == "video")
    tags = {**js.get("format", {}).get("tags", {}), **v.get("tags", {})}
    return dict(w=int(v["width"]), h=int(v["height"]), pix_fmt=v.get("pix_fmt"), transfer=v.get("color_transfer", "unknown"),
                primaries=v.get("color_primaries", "unknown"), space=v.get("color_space", "unknown"), range=v.get("color_range", "unknown"),
                bits=int(v.get("bits_per_raw_sample") or (10 if "10" in (v.get("pix_fmt") or "") else 8)),
                duration=float(js["format"].get("duration", 0)), make=tags.get("com.apple.quicktime.make") or tags.get("make") or "",
                model=tags.get("com.apple.quicktime.model") or tags.get("model") or "", encoder=tags.get("encoder", ""))


def is_hdr(p): return p["transfer"] in ("arib-std-b67", "smpte2084")   # BT.2020 primaries alone can be SDR or log


def sdr_filter(p):
    """HDR (HLG/PQ, BT.2020) -> SDR Rec.709. iPhone HDR is HLG + Dolby Vision 8.4; read as SDR it looks washed out."""
    if not is_hdr(p): return None
    return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


# ---- input transforms (log -> Rec.709 display). Never grade log with wheels alone: normalise first.
APPLE_LOG = dict(R0=-0.05641088, Rt=0.01, c=47.28711236, b=0.00964052, g=0.08550479, d=0.69336945)   # Apple Log Profile white paper
M2020_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def apple_log_decode(P):
    k = APPLE_LOG; Pt = k["c"] * (k["Rt"] - k["R0"]) ** 2
    return np.where(P >= Pt, 2 ** ((P - k["d"]) / k["g"]) - k["b"], np.sqrt(np.clip(P, 0, None) / k["c"]) + k["R0"])


def filmic(x):   # Narkowicz ACES-fit display curve; scene 0.18 -> display 0.125 (~0.42 Rec.709 code) with exposure 0.553
    x = np.clip(x, 0, None) * 0.553
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def write_input_cube(path, kind, n=65):
    g = np.linspace(0, 1, n); B, G, R = np.meshgrid(g, g, g, indexing="ij")
    rgb = np.stack([R, G, B], -1).reshape(-1, 3)
    if kind == "apple_log":
        lin = apple_log_decode(rgb) @ M2020_709.T
        out = filmic(lin) ** (1 / 2.4)
    else:
        raise ValueError(kind)
    with open(path, "w") as f:
        f.write(f"TITLE \"{kind} to Rec709\"\nLUT_3D_SIZE {n}\n")
        for r, g_, b in np.clip(out, 0, 1): f.write(f"{r:.6f} {g_:.6f} {b:.6f}\n")
    return path


def input_filter(p, kind):
    """Filter that brings the source to display-referred Rec.709 before measuring or grading."""
    if kind in (None, "auto"):
        txt = " ".join(str(v) for v in (p.get("encoder"), p.get("transfer"), p.get("model"))).lower()
        if "apple log" in txt or "applelog" in txt: kind = "apple_log"
        elif is_hdr(p): kind = "hdr"
        elif p["primaries"] == "bt2020":   # wide gamut without an HDR transfer: on iPhone this is Apple Log
            kind = "apple_log"; print("note: BT.2020 primaries with no HLG/PQ transfer -> treating as Apple Log (pass --input rec709 if wrong)")
        else: kind = "rec709"
    if kind == "rec709": return None, kind
    if kind == "hdr": return (sdr_filter(p) if has_zscale() else None), kind
    if kind == "apple_log":
        cube = Path(tempfile.gettempdir()) / "cine_applelog_to_709.cube"
        if not cube.exists(): write_input_cube(cube, "apple_log")
        mat = "2020_ncl" if p["space"] in ("bt2020nc", "bt2020c", "unknown") else "709"
        return (f"zscale=matrixin={mat}:rangein=limited:range=full,format=gbrpf32le,lut3d=file='{_ffpath(cube)}':interp=tetrahedral,"
                f"zscale=matrix=709:range=limited,format=yuv420p"), kind
    sys.exit(f"unknown --input {kind}: use auto, rec709, hdr or apple_log")


def has_zscale():
    return "zscale" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout


def frames_at(src, times, w=480, pre=None):
    out = []
    for t in times:
        vf = (pre + "," if pre else "") + f"scale={w}:-2:flags=area,format=rgb24"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", "-vf", vf,
                              "-f", "rawvideo", "-"], capture_output=True).stdout
        if not raw: continue
        hh = len(raw) // (w * 3)
        out.append(np.frombuffer(raw[: hh * w * 3], np.uint8).reshape(hh, w, 3).astype(np.float32) / 255.0)
    return out


def shots(src, dur, thresh=0.32, cuts=None):
    """Shot segments. Known cut points (from an EDL) beat detection: pass cuts=[t, ...]."""
    if cuts:
        b = [0.0] + sorted(c for c in cuts if 0.15 < c < dur - 0.15) + [dur]
        return [(b[i], b[i + 1]) for i in range(len(b) - 1) if b[i + 1] - b[i] > 0.1]
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-vf", f"select='gt(scene,{thresh})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    cuts = sorted({round(float(x), 3) for x in __import__("re").findall(r"pts_time:([\d.]+)", r)})
    b = [0.0] + [c for c in cuts if 0.4 < c < dur - 0.4] + [dur]
    segs = [(b[i], b[i + 1]) for i in range(len(b) - 1) if b[i + 1] - b[i] > 0.2]
    return segs or [(0.0, dur)]


# ------------------------------------------------------------------ measurement
def ycbcr(rgb):
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    Y = 0.2126 * R + 0.7152 * G + 0.0722 * B
    return Y, (B - Y) / 1.8556, (R - Y) / 1.5748


_seg = None


def skin_mask(rgb):
    """Face + body skin pixels via MediaPipe selfie-multiclass (categories 2 body-skin, 3 face-skin). Falls back to a hue box."""
    global _seg
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        if _seg is None:
            from reel import model
            _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
                base_options=BaseOptions(model_asset_path=model("seg")), output_category_mask=True))
        u8 = np.ascontiguousarray((rgb * 255).astype(np.uint8))
        cm = np.squeeze(_seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=u8)).category_mask.numpy_view())
        m = (cm == 3) | (cm == 2)
        return m, bool((cm == 3).sum() > 50)
    except Exception:
        Y, Cb, Cr = ycbcr(rgb); ang = np.degrees(np.arctan2(Cr, Cb)) % 360; C = np.hypot(Cb, Cr)
        return (abs(ang - SKIN_ANGLE) < 20) & (C > 0.03) & (Y > 0.15) & (Y < 0.9), False


def measure(rgb):
    Y, Cb, Cr = ycbcr(rgb); C = np.hypot(Cb, Cr)
    q = lambda a, p: float(np.percentile(a, p))
    neutral = (C < 0.035) & (Y > 0.18) & (Y < 0.85)
    sk, face = skin_mask(rgb)
    st = dict(y_p1=q(Y, 1), y_p5=q(Y, 5), y_p50=q(Y, 50), y_p95=q(Y, 95), y_p99=q(Y, 99), y_mean=float(Y.mean()),
              clip_pct=float((rgb.max(-1) >= 0.985).mean() * 100), crush_pct=float((Y <= 0.02).mean() * 100),
              sat_mean=float(C.mean()), sat_p95=q(C, 95), neutral_pct=float(neutral.mean() * 100),
              rgb_mid=[float(rgb[..., k][(Y > 0.3) & (Y < 0.7)].mean()) if ((Y > 0.3) & (Y < 0.7)).any() else 0.5 for k in range(3)])
    if neutral.sum() > 200:
        st["cast_cb"], st["cast_cr"] = float(Cb[neutral].mean()), float(Cr[neutral].mean())
        st["neutral_rgb"] = [float(rgb[..., k][neutral].mean()) for k in range(3)]
    if sk.sum() > 300:
        ang = np.degrees(np.arctan2(Cr[sk], Cb[sk])) % 360
        st["skin_angle"] = float(np.median(ang)); st["skin_y"] = float(np.median(Y[sk])); st["skin_sat"] = float(np.median(C[sk]))
        st["skin_face"] = face; st["skin_pct"] = float(sk.mean() * 100)
    return st


def avg_stats(ss):
    keys = set.intersection(*[set(s) for s in ss]) if ss else set()
    out = {}
    for k in keys:
        v = [s[k] for s in ss]
        out[k] = (np.mean(v, 0).tolist() if isinstance(v[0], list) else (any(v) if isinstance(v[0], bool) else float(np.mean(v))))
    return out


def diagnose(st, p):
    iss = []
    if st["y_p50"] < 0.25: iss.append(("underexposed", f"median luma {st['y_p50']:.2f} (dark)"))
    if st["y_p50"] > 0.65: iss.append(("overexposed", f"median luma {st['y_p50']:.2f} (bright)"))
    if st["clip_pct"] > 2: iss.append(("clipped_highlights", f"{st['clip_pct']:.1f}% clipped"))
    if st["crush_pct"] > 4: iss.append(("crushed_shadows", f"{st['crush_pct']:.1f}% crushed"))
    if st["y_p95"] - st["y_p5"] < 0.45 and st["y_p5"] > 0.08: iss.append(("flat_or_log", f"range {st['y_p5']:.2f}-{st['y_p95']:.2f}"))
    if st["y_p1"] > 0.10: iss.append(("lifted_blacks", f"black point {st['y_p1']:.2f}"))
    if "cast_cb" in st:
        mag = math.hypot(st["cast_cb"], st["cast_cr"]) * 100
        if mag > 1.6:
            ang = math.degrees(math.atan2(st["cast_cr"], st["cast_cb"])) % 360
            name = ("magenta" if 20 < ang < 110 else "red/orange (warm)" if 110 <= ang < 170 else "yellow-green" if 170 <= ang < 250
                    else "green" if 250 <= ang < 300 else "blue (cool)")
            iss.append(("color_cast", f"{name} cast on neutrals ({mag:.1f})"))
    if st["sat_p95"] > 0.30: iss.append(("oversaturated", f"sat p95 {st['sat_p95']:.2f}"))
    if st["sat_mean"] < 0.03: iss.append(("washed_out", f"mean saturation {st['sat_mean']:.3f}"))
    if "skin_angle" in st:
        d = st["skin_angle"] - SKIN_ANGLE
        if abs(d) > 12: iss.append(("skin_hue", f"skin at {st['skin_angle']:.0f}° ({'toward magenta/red' if d < 0 else 'toward yellow/green'}; line 123°)"))
        if st["skin_sat"] > 0.20: iss.append(("skin_oversaturated", f"skin sat {st['skin_sat']:.2f}"))
    if is_hdr(p): iss.append(("hdr_source", f"{p['transfer']}/{p['primaries']}: tone-map to Rec.709 before grading"))
    return iss


def cmd_analyze(a):
    p = probe(a.src); pre, kind = input_filter(p, getattr(a, "input", "auto"))
    segs = shots(a.src, p["duration"])
    rep = dict(source=str(a.src), probe=p, shots=[])
    for s, e in segs:
        ts = [s + (e - s) * f for f in (0.2, 0.5, 0.8)]
        st = avg_stats([measure(f) for f in frames_at(a.src, ts, pre=pre)])
        rep["shots"].append(dict(start=round(s, 2), end=round(e, 2), stats=st, issues=diagnose(st, p)))
    allst = avg_stats([x["stats"] for x in rep["shots"]])
    rep["overall"] = dict(stats=allst, issues=diagnose(allst, p))
    y = [x["stats"]["y_p50"] for x in rep["shots"]]
    rep["consistency"] = dict(luma_spread=round(max(y) - min(y), 3), shots=len(segs))
    if a.json: Path(a.json).write_text(json.dumps(rep, indent=1))
    print(f"{Path(a.src).name}: {p['w']}x{p['h']} {p['pix_fmt']} {p['bits']}-bit transfer={p['transfer']} primaries={p['primaries']} "
          f"{(p['make'] + ' ' + p['model']).strip()} | {len(segs)} shot(s), luma spread {rep['consistency']['luma_spread']}")
    for k, x in enumerate(rep["shots"]):
        st = x["stats"]
        sk = f" skin {st['skin_angle']:.0f}°/Y{st['skin_y']:.2f}" if "skin_angle" in st else ""
        print(f"  shot {k} {x['start']:.1f}-{x['end']:.1f}s  Y p1/50/99 {st['y_p1']:.2f}/{st['y_p50']:.2f}/{st['y_p99']:.2f} "
              f"clip {st['clip_pct']:.1f}% sat {st['sat_mean']:.3f}{sk}  " + "; ".join(i[1] for i in x["issues"]))
    return rep


# ------------------------------------------------------------------ the transform (correction + look) -> .cube
def to_lin(x): return np.where(x <= 0.081, x / 4.5, ((x + 0.099) / 1.099) ** (1 / 0.45))
def to_709(x): x = np.clip(x, 0, None); return np.where(x < 0.018, x * 4.5, 1.099 * x ** 0.45 - 0.099)


def correction_params(st, pp, strength=1.0):
    """Measured primary correction toward neutral, scope-sane targets. Returns dict used by transform()."""
    c = dict(wb=[1.0, 1.0, 1.0], exp=0.0, black=0.0, white=1.0)
    # white balance from neutrals (gray-world on near-neutral pixels), partial so intended light survives
    if "neutral_rgb" in st and st.get("neutral_pct", 0) > 2:
        n = to_lin(np.array(st["neutral_rgb"])); g = n.mean() / np.maximum(n, 1e-4)
        k = pp.get("wb_strength", 0.65) * strength
        c["wb"] = np.clip(1 + (g - 1) * k, 0.85, 1.18).tolist()
    # exposure: faces first (skin luma target), else median target; limited to +-1 stop
    if st.get("skin_face") and "skin_y" in st:
        tgt = pp.get("skin_y", 0.56); cur = st["skin_y"]
    else:
        tgt = pp.get("mid_y", 0.44); cur = st["y_p50"]
    stops = math.log2(max(1e-3, to_lin(np.array(tgt))) / max(1e-3, to_lin(np.array(cur))))
    stops = float(np.clip(stops * strength, -1.0, 1.0))
    # never push p99 into clip with exposure: leave that to the roll-off
    c["exp"] = stops
    # black / white points: re-seat a lifted black, stretch a dim white
    if st["y_p1"] > 0.06: c["black"] = min(0.12, (st["y_p1"] - 0.03)) * strength
    if st["y_p99"] < 0.85: c["white"] = max(0.80, st["y_p99"] + 0.05)
    return c


def transform(rgb, corr, look, skin_protect=True):
    """rgb: (...,3) Rec.709 display-referred 0..1 -> graded. Correction in scene-linear-ish, look in display space."""
    x = rgb.astype(np.float64)
    # --- correction
    x = (x - corr["black"]) / max(1e-3, corr["white"] - corr["black"])
    lin = to_lin(np.clip(x, 0, 2)) * np.array(corr["wb"]) * (2.0 ** corr["exp"])
    x = to_709(lin)
    Y0, Cb0, Cr0 = ycbcr(x)
    # skin weight (for protection) from hue proximity to the skin line and moderate chroma
    ang = np.degrees(np.arctan2(Cr0, Cb0)) % 360; C0 = np.hypot(Cb0, Cr0)
    sw = np.clip(1 - np.abs(((ang - SKIN_ANGLE + 180) % 360) - 180) / 28.0, 0, 1) * np.clip((C0 - 0.015) / 0.04, 0, 1) * np.clip((Y0 - 0.08) / 0.1, 0, 1)
    # --- look: tone
    L = look
    pv = L.get("pivot", 0.42); ct = L.get("contrast", 1.0)
    def scurve(v):
        d = v - pv; return pv + np.sign(d) * (np.abs(d) ** 1.0) * ct / (1 + (ct - 1) * np.abs(d) * 1.2)
    x = scurve(x)
    knee = L.get("rolloff_knee", 0.82)
    over = np.clip(x - knee, 0, None); x = np.where(x > knee, knee + (1 - knee) * (1 - np.exp(-over / (1 - knee) * 1.6)) / (1 - np.exp(-1.6)), x)
    fade = L.get("fade", 0.0); x = fade + x * (1 - fade - L.get("highlight_dim", 0.0))
    x = np.clip(x, 0, 1)
    # --- look: color (in YCbCr so luminance stays put)
    Y, Cb, Cr = ycbcr(x)
    sh_w = np.clip(1 - Y / 0.45, 0, 1) ** 1.5; hi_w = np.clip((Y - 0.55) / 0.45, 0, 1) ** 1.5; mid_w = 1 - np.maximum(sh_w, hi_w)
    sc = np.array(L.get("shadow_tint", [0.0, 0.0])); hc = np.array(L.get("highlight_tint", [0.0, 0.0])); mc = np.array(L.get("mid_tint", [0.0, 0.0]))
    dCb = sc[0] * sh_w + hc[0] * hi_w + mc[0] * mid_w; dCr = sc[1] * sh_w + hc[1] * hi_w + mc[1] * mid_w
    sat = L.get("saturation", 1.0)
    # luminance-dependent saturation (film: desaturate shadows/highlights) and hue-vs-sat (greens/blues)
    satmap = sat * (1 - L.get("sat_shadow_cut", 0.0) * sh_w - L.get("sat_highlight_cut", 0.0) * hi_w)
    a2 = np.degrees(np.arctan2(Cr, Cb)) % 360
    for (h0, width, k) in L.get("hue_sat", []):   # e.g. [[240, 40, 0.75]] = greens down 25%
        satmap = satmap * (1 - (1 - k) * np.clip(1 - np.abs(((a2 - h0 + 180) % 360) - 180) / width, 0, 1))
    nCb = Cb * satmap + dCb; nCr = Cr * satmap + dCr
    # skin protection: skin keeps the corrected hue/sat, gets only a fraction of the creative color move
    if skin_protect:
        k = sw * L.get("skin_protect", 0.75)
        sk_sat = L.get("skin_sat", 1.0)
        nCb = nCb * (1 - k) + Cb * sk_sat * k; nCr = nCr * (1 - k) + Cr * sk_sat * k
    R = Y + 1.5748 * nCr; B = Y + 1.8556 * nCb; G = (Y - 0.2126 * R - 0.0722 * B) / 0.7152
    out = np.stack([R, G, B], -1)
    mix = L.get("intensity", 1.0)
    if mix < 1: out = out * mix + x * (1 - mix)   # intensity blends the look over the corrected image
    return np.clip(out, 0, 1)


def write_cube(path, corr, look, n=33, skin_protect=True):
    g = np.linspace(0, 1, n)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")      # .cube order: red changes fastest
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    out = transform(rgb, corr, look, skin_protect)
    with open(path, "w") as f:
        f.write(f'TITLE "cinematic-editor"\nLUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        f.write("\n".join(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}" for v in out)); f.write("\n")


# ------------------------------------------------------------------ finishing (spatial effects)
def finishing_chain(fx, w, h):
    """Returns a filter_complex fragment from [in] to [out]: halation, bloom, vignette, grain."""
    parts = ["[in]null[f0]"]; cur = "f0"; n = 0
    def nxt():
        nonlocal n; n += 1; return f"f{n}"
    if fx.get("halation", 0) > 0:
        s = fx["halation"]; o = nxt()
        parts.append(f"[{cur}]split[ha][hb];[hb]curves=all='0/0 0.72/0 1/1',gblur=sigma={max(4, w / 140):.1f},"
                     f"colorchannelmixer=rr=1:gg=0.25:bb=0.08[hg];[ha][hg]blend=all_mode=screen:all_opacity={s:.2f}[{o}]"); cur = o
    if fx.get("bloom", 0) > 0:
        s = fx["bloom"]; o = nxt()
        parts.append(f"[{cur}]split[ba][bb];[bb]curves=all='0/0 0.6/0.05 1/1',gblur=sigma={max(8, w / 60):.1f}[bg];"
                     f"[ba][bg]blend=all_mode=screen:all_opacity={s:.2f}[{o}]"); cur = o
    if fx.get("vignette", 0) > 0:
        o = nxt(); parts.append(f"[{cur}]vignette=angle={0.35 + 0.5 * fx['vignette']:.2f}:mode=forward[{o}]"); cur = o
    if fx.get("grain", 0) > 0:
        o = nxt(); parts.append(f"[{cur}]noise=c0s={int(fx['grain'] * 18)}:c0f=t+u:c1s=0:c2s=0[{o}]"); cur = o
    parts.append(f"[{cur}]null[out]")
    return ";".join(parts)


# ------------------------------------------------------------------ grade
def load_presets():
    return json.loads(PRESETS.read_text())["presets"]


def cmd_grade(a):
    presets = load_presets()
    if a.preset not in presets: sys.exit(f"unknown preset {a.preset}; options: {', '.join(presets)}")
    P = presets[a.preset]; look = dict(P["look"]); look["intensity"] = a.intensity
    pp = P.get("correct", {}); fx = P.get("finish", {})
    p = probe(a.src); hdr_vf, kind = input_filter(p, a.input)
    if kind != "rec709": print(f"input transform: {kind}")
    if is_hdr(p) and not hdr_vf: print("warning: HDR source but ffmpeg lacks zscale; grading the HLG/PQ signal as-is (may look washed out)")
    known = [float(x) for x in (getattr(a, "cuts", None) or "").split(",") if x.strip()]
    segs = [(0.0, p["duration"])] if a.single else shots(a.src, p["duration"], thresh=0.22, cuts=known)
    work = Path(tempfile.mkdtemp(prefix="grade_")); parts = []
    ref = None
    if a.match_ref is not None:
        ref = avg_stats([measure(f) for f in frames_at(a.src, [a.match_ref], pre=hdr_vf)])
    report = []
    for k, (s, e) in enumerate(segs):
        fr = frames_at(a.src, [s + (e - s) * f for f in (0.25, 0.5, 0.75)], pre=hdr_vf)
        st = avg_stats([measure(f) for f in fr])
        tgt = dict(pp)
        if ref is not None:  # shot matching to a hero reference: aim this shot at the reference's measured exposure
            tgt["mid_y"] = ref["y_p50"]; tgt["skin_y"] = ref.get("skin_y", tgt.get("skin_y", 0.56))
        corr = correction_params(st, tgt, 0.0 if a.no_correct else 1.0)
        # self-check: predict this shot's result on its own frames; if the LOOK crushes or clips beyond the source, soften it
        slook = dict(look); guard = []
        for it in range(6):
            pr = avg_stats([measure(transform(f, corr, slook, not a.no_skin_protect)) for f in fr[:2]]) if fr else None
            if not pr: break
            crush_lim = max(3.0, st["crush_pct"] + 1.5); clip_lim = max(1.5, st["clip_pct"] + 1.0)
            if pr["crush_pct"] <= crush_lim and pr["clip_pct"] <= clip_lim: break
            if pr["crush_pct"] > crush_lim:
                slook["contrast"] = 1 + (slook.get("contrast", 1.0) - 1) * 0.6; slook["fade"] = slook.get("fade", 0.0) + 0.012
                corr["black"] = max(0.0, corr["black"] * 0.5)
            if pr["clip_pct"] > clip_lim:
                slook["rolloff_knee"] = max(0.6, slook.get("rolloff_knee", 0.82) - 0.05)   # highlights via roll-off, never exposure (that crushes dim shots)
            guard.append(f"pass {it + 1}: predicted crush {pr['crush_pct']:.1f}% clip {pr['clip_pct']:.1f}% -> softened")
        if guard: print(f"  shot {k}: grade self-check softened the look ({guard[-1]})")
        cube = work / f"s{k}.cube"; write_cube(cube, corr, slook, skin_protect=not a.no_skin_protect)
        out = work / f"s{k}.mp4"
        vf = (hdr_vf + "," if hdr_vf else "") + f"format=rgb24,lut3d=file='{_ffpath(cube)}':interp=tetrahedral"
        fc = f"[0:v]{vf}[in];" + finishing_chain(fx, p["w"], p["h"]) + ";[out]format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[v]"
        sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", str(a.src), "-filter_complex", fc,
            "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-g", "30", str(out)])
        parts.append(out); report.append(dict(shot=k, start=s, end=e, correction=corr, self_check=guard))
    lst = work / "list.txt"; lst.write_text("".join(f"file '{Path(x).as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n" for x in parts))
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(a.src), "-map", "0:v", "-map", "1:a?",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(a.out)])
    Path(str(a.out) + ".grade.json").write_text(json.dumps(dict(preset=a.preset, intensity=a.intensity, shots=report, finish=fx), indent=1))
    print(f"graded {len(segs)} shot(s) with '{a.preset}' -> {a.out}")
    if not a.no_qc:
        qa = argparse.Namespace(src=a.out, ref=a.src, json=None, preset=a.preset); cmd_qc(qa)


# ------------------------------------------------------------------ QC
def cmd_qc(a):
    p = probe(a.src); segs = shots(a.src, p["duration"])
    excl = getattr(a, "exclude", None) or []      # (s, e) ranges of intentional inserts (b-roll, title cards) left out of shot matching
    rows = [avg_stats([measure(f) for f in frames_at(a.src, [s + (e - s) * f for f in (0.3, 0.7)])]) for s, e in segs]
    match_rows = [r for r, (s, e) in zip(rows, segs) if not any(s >= x0 - 0.15 and e <= x1 + 0.15 for x0, x1 in excl)] or rows
    ref_crush = ref_clip = None
    if getattr(a, "ref", None):
        # like-for-like: measure the reference at the SAME timestamps as the output; attribute only the excess to the grade
        rp = probe(a.ref); rpre, _ = input_filter(rp, "auto")
        same = abs(rp["duration"] - p["duration"]) < 0.5
        excess_c, excess_k, worst = [], [], None
        for (s, e), r in zip(segs, rows):
            ts = [s + (e - s) * f for f in (0.3, 0.7)]
            rr = avg_stats([measure(f) for f in frames_at(a.ref, ts, pre=rpre)]) if same else None
            if rr:
                excess_c.append((r["crush_pct"] - rr["crush_pct"], r["crush_pct"], rr["crush_pct"], s))
                excess_k.append((r["clip_pct"] - rr["clip_pct"], r["clip_pct"], rr["clip_pct"], s))
        if excess_c:
            wc = max(excess_c); wk = max(excess_k)
            ref_crush = max(x[2] for x in excess_c if x[1] == max(y[1] for y in excess_c)); ref_clip = max(x[2] for x in excess_k if x[1] == max(y[1] for y in excess_k))
            a._grade_added = dict(crush=wc, clip=wk)
    res = []
    def chk(ok, name, msg, sev="WARN"): res.append(("PASS" if ok else sev, name, msg))
    clip = max(r["clip_pct"] for r in rows); crush = max(r["crush_pct"] for r in rows)
    ga = getattr(a, "_grade_added", None)
    def src_note(v, rv):
        if ga is not None:
            key = "crush" if v == crush else "clip"; d, o, r_, t = ga[key]
            return (f" (worst shot already {rv:.1f}% in the source at the same moment; the grade adds at most {d:+.1f} points anywhere"
                    + (f", near {t:.1f}s: soften contrast there)" if d > 2.0 else ": baked in at capture, fix on set or accept)"))
        if rv is None: return ""
        return (f" (source already {rv:.1f}%: baked in at capture, not introduced by the grade; fix = expose brighter on set, or accept)"
                if v <= rv + 2.0 else f" (source {rv:.1f}%: the GRADE added {v - rv:.1f} points; reduce contrast/lower blacks less)")
    chk(clip < 1.5, "highlights", f"max clipped {clip:.2f}% (target < 1.5% unless intentional)" + (src_note(clip, ref_clip) if clip >= 1.5 else ""))
    chk(crush < 3.0, "shadows", f"max crushed {crush:.2f}% (target < 3%: keep shadow detail)" + (src_note(crush, ref_crush) if crush >= 3.0 else ""))
    sk = [r for r in rows if "skin_angle" in r]
    if sk:
        dev = max(abs(r["skin_angle"] - SKIN_ANGLE) for r in sk); ssat = max(r["skin_sat"] for r in sk)
        if ssat < 0.012: res.append(("INFO", "skin hue", f"skin is near-neutral (chroma {ssat:.3f}): monochrome/desaturated look, hue check skipped"))
        else: chk(dev < 14, "skin hue", f"max skin deviation {dev:.1f}° from the 123° line (natural skin sits a few degrees clockwise)")
        chk(ssat < 0.19, "skin saturation", f"max skin chroma {ssat:.3f} (orange/magenta skin above ~0.19)")
    else:
        res.append(("INFO", "skin", "no skin detected"))
    satp = max(r["sat_p95"] for r in rows); chk(satp < 0.30, "saturation", f"p95 chroma {satp:.3f} (garish above ~0.30)")
    y = [r["y_p50"] for r in match_rows]; chk(max(y) - min(y) < 0.12, "shot match (exposure)", f"median-luma spread {max(y) - min(y):.3f} across {len(match_rows)} shot(s)"
                                                + (f" ({len(rows) - len(match_rows)} intentional insert(s) excluded)" if len(match_rows) < len(rows) else ""))
    casts = [math.hypot(r.get("cast_cb", 0), r.get("cast_cr", 0)) * 100 for r in match_rows]
    chk(max(casts) - min(casts) < 2.0, "shot match (white balance)", f"neutral-cast spread {max(casts) - min(casts):.2f}")
    mid = np.mean([r["y_p50"] for r in rows]); chk(0.22 < mid < 0.62, "mobile readability", f"average median luma {mid:.2f} (phones in daylight need ~0.22+; low-key looks may sit lower on purpose)")
    for r in res: print(f"  [{r[0]}] {r[1]}: {r[2]}")
    if getattr(a, "json", None): Path(a.json).write_text(json.dumps(res, indent=1))
    return res


def _skin_line_png(path, size=300):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size / 2
    a = math.radians(SKIN_ANGLE); r = size * 0.48
    d.line([(c, c), (c + r * math.cos(a), c - r * math.sin(a))], fill=(255, 200, 120, 230), width=2)   # Cb right, +Cr up
    d.text((c + r * math.cos(a) - 30, c - r * math.sin(a) - 4), "skin 123", fill=(255, 200, 120, 230))
    im.save(path)


def cmd_scopes(a):
    p = probe(a.src); hdr = sdr_filter(p) if (is_hdr(p) and has_zscale()) else None
    pre = (hdr + "," if hdr else "")
    line = Path(tempfile.mkdtemp()) / "skin.png"; _skin_line_png(line)
    fc = (f"[0:v]{pre}scale=640:-2,format=yuv444p,split=4[a][b][c][d];"
          "[a]waveform=mode=column:intensity=0.08:graticule=green:flags=numbers+dots:scale=ire,scale=640:300[w];"
          "[b]vectorscope=mode=color3:graticule=color:flags=name:intensity=0.15,scale=300:300[v0];[v0][1:v]overlay[v];"
          "[c]format=gbrp,waveform=mode=column:components=7:display=parade:intensity=0.08:graticule=green,scale=640:300[p];"
          "[d]histogram=display_mode=overlay:levels_mode=linear,scale=300:300[h];"
          "[w][v]hstack[top];[p][h]hstack[bot];[top][bot]vstack[out]")
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{a.at}", "-i", str(a.src), "-i", str(line), "-frames:v", "1", "-filter_complex", fc,
        "-map", "[out]", str(a.out)])
    print("scopes ->", a.out, "(waveform IRE | vectorscope + 123deg skin line | RGB parade | histogram)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("analyze"); x.add_argument("src"); x.add_argument("--json"); x.add_argument("--input", default="auto", help="auto|rec709|hdr|apple_log")
    x = sp.add_parser("scopes"); x.add_argument("src"); x.add_argument("--at", type=float, default=1.0); x.add_argument("--out", required=True)
    x = sp.add_parser("grade"); x.add_argument("src"); x.add_argument("out"); x.add_argument("--preset", required=True)
    x.add_argument("--input", default="auto", help="auto|rec709|hdr|apple_log (log footage MUST be normalised first)")
    x.add_argument("--intensity", type=float, default=1.0); x.add_argument("--no-correct", action="store_true")
    x.add_argument("--no-skin-protect", action="store_true"); x.add_argument("--match-ref", type=float)
    x.add_argument("--single", action="store_true", help="treat as one shot"); x.add_argument("--cuts", help="known cut times from the EDL, e.g. 2.0,4.0,6.1"); x.add_argument("--no-qc", action="store_true")
    x = sp.add_parser("qc"); x.add_argument("src"); x.add_argument("--ref"); x.add_argument("--json")
    sp.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "list":
        for k, v in load_presets().items(): print(f"{k:22} {v['emotion']}")
        return
    {"analyze": cmd_analyze, "scopes": cmd_scopes, "grade": cmd_grade, "qc": cmd_qc}[a.cmd](a)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE)); main()
