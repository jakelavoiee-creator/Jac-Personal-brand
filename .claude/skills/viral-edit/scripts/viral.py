#!/usr/bin/env python3
"""viral-edit: raw talking clip -> word-triggered "dynamic reveal" edit (text behind the subject, counters,
search bar, photo cards, chart, measure line), cool grade, synced SFX, mastered audio.

  python3 viral.py prep RAW.mp4 --job JOB/ [--vertical] [--lang en] [--no-tighten]
      -> JOB/base.mp4 (tightened, normalised), JOB/words.json, JOB/matte.mp4, JOB/beats.suggest.json
  (edit JOB/beats.json: start from beats.suggest.json; see SKILL.md for every beat type)
  python3 viral.py render JOB/ [--sfx JOB/sfx/] [--grade cool|warm|none] [--out JOB/final.mp4]

All beat times are in OUTPUT (tightened) seconds: read them off JOB/words.json, which is already remapped.
"""
import argparse, base64, json, math, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent
sys.path.insert(0, str(SKILLS / "reel-director/scripts"))
sys.path.insert(0, str(SKILLS / "sfx-mastery/scripts"))
FONTS = HERE.parent / "assets/fonts"
HF_CLI = Path.home() / ".claude/skills/hyperframes/scripts/plugin-cli.mjs"
FPS = 30


def log(*a): print("[viral]", *a, file=sys.stderr, flush=True)


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode: sys.exit(f"failed: {' '.join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}")
    return r.stdout


def probe_wh(p):
    st = json.loads(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation", "-of", "json", str(p)]))["streams"][0]
    w, h = st["width"], st["height"]
    if any(abs(int(d.get("rotation", 0))) == 90 for d in st.get("side_data_list", [])): w, h = h, w
    return w, h


def dur_of(p): return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


# ------------------------------------------------------------------ prep
NUMWORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
NUMWORDS.update({"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100, "half": 50})


def suggest(words, W, H):
    """Heuristic first draft. The agent rewrites it into beats.json with taste."""
    beats = []; last = -9
    clean = lambda w: re.sub(r"[^\w$%'-]", "", w)
    for i, w in enumerate(words):
        t = w["s"]; tok = clean(w["w"]); low = tok.lower()
        if t - last < 2.5: continue
        nxt = " ".join(clean(x["w"]) for x in words[i + 1:i + 3])
        if re.fullmatch(r"\$?\d+[%k]?", tok) or low in NUMWORDS:
            n = int(re.sub(r"\D", "", tok) or 0) if re.search(r"\d", tok) else NUMWORDS[low]
            beats.append(dict(type="counter", at=round(t, 2), to=n, frm=max(0, n - 3) if n > 3 else 0,
                              small=clean(words[i - 1]["w"]) if i else "", label=nxt, dur=2.2)); last = t
        elif tok[:1].isupper() and i > 0 and not words[i - 1]["w"].rstrip().endswith((".", "?", "!")) and len(tok) > 3:
            prev = " ".join(clean(x["w"]) for x in words[max(0, i - 2):i]).lower()
            beats.append(dict(type="reveal", at=round(t, 2), small=prev, big=tok.lower(), dur=2.0)); last = t
    return beats


def tighten_segments(words, dur, gap=0.40, pad=0.08):
    from reel import plan_cuts
    return plan_cuts(words, dur, gap=gap, pad=pad)


def cut_concat(src, segs, out, W, H, grade=None):
    """Fast, frame-accurate cut + normalise with one ffmpeg filter graph."""
    parts = []; n = len(segs)
    fc = [f"[0:v]split={n}" + "".join(f"[sv{k}]" for k in range(n)), f"[0:a]asplit={n}" + "".join(f"[sa{k}]" for k in range(n))] if n > 1 else []
    for k, (s, e) in enumerate(segs):
        vi, ai = (f"[sv{k}]", f"[sa{k}]") if n > 1 else ("[0:v]", "[0:a]")
        fc.append(f"{vi}trim=start={s}:end={e},setpts=PTS-STARTPTS[v{k}];{ai}atrim=start={s}:end={e},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.008,afade=t=out:st={max(0, e - s - 0.008):.3f}:d=0.008[a{k}]")
        parts.append(f"[v{k}][a{k}]")
    fc.append(f"{''.join(parts)}concat=n={len(segs)}:v=1:a=1[cv][ca]")
    fc.append(f"[cv]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1[ov]")
    fc.append("[ca]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000[oa]")
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", ";".join(fc), "-map", "[ov]", "-map", "[oa]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-g", str(FPS), "-pix_fmt", "yuv420p", "-ac", "1", str(out)])


def make_matte(base, out):
    """Per-frame person matte (MediaPipe selfie multiclass), temporally smoothed and feathered."""
    import cv2, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    from reel import model
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=model("seg")), output_category_mask=False, output_confidence_masks=True))
    cap = cv2.VideoCapture(str(base)); W, H = int(cap.get(3)), int(cap.get(4))
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv420p", "-g", str(FPS), str(out)],
                           stdin=subprocess.PIPE)
    prev = None; n = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        small = cv2.resize(f, (W // 2, H // 2))
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))))
        bg = r.confidence_masks[0].numpy_view()                       # class 0 = background
        m = np.clip(1.0 - bg, 0, 1).astype(np.float32)
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        m = np.clip((m - 0.35) / 0.3, 0, 1)                           # harden the edge band
        prev = m if prev is None else 0.6 * m + 0.4 * prev            # temporal smoothing kills flicker
        mm = cv2.GaussianBlur(prev, (0, 0), 1.5)
        enc.stdin.write((mm * 255).astype(np.uint8).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); seg.close()
    return n


def cmd_prep(a):
    from reel import transcribe
    job = Path(a.job); job.mkdir(parents=True, exist_ok=True); t0 = time.time()
    w, h = probe_wh(a.src)
    W, H = (1080, 1920) if (a.vertical or h > w) else (1920, int(round(1920 * h / w / 2)) * 2)
    # transcript on the raw audio, then tighten
    raw_wav = job / "raw16.wav"
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(a.src), "-ac", "1", "-ar", "16000", str(raw_wav)])
    words = transcribe(raw_wav, a.lang, a.whisper)
    D = dur_of(a.src)
    segs = [(0.0, D)] if a.no_tighten else tighten_segments(words, D)
    cut_concat(a.src, segs, job / "base.mp4", W, H)
    # remap words to output time
    out_words = []; acc = 0.0; offs = []
    for s, e in segs: offs.append(acc); acc += e - s
    for wd in words:
        for (s, e), o in zip(segs, offs):
            if s <= wd["s"] <= e:
                out_words.append(dict(w=wd["w"], s=round(o + wd["s"] - s, 3), e=round(o + min(wd["e"], e) - s, 3))); break
    (job / "words.json").write_text(json.dumps(out_words, indent=0, ensure_ascii=False))
    (job / "segments.json").write_text(json.dumps(segs))
    log(f"base {acc:.1f}s ({len(segs)} segs) {W}x{H}; transcript {len(out_words)} words")
    n = make_matte(job / "base.mp4", job / "matte.mp4"); log(f"matte {n} frames")
    sug = suggest(out_words, W, H)
    (job / "beats.suggest.json").write_text(json.dumps(dict(size=[W, H], grade="cool", beats=sug), indent=1, ensure_ascii=False))
    txt = " ".join(f"{x['w']}@{x['s']}" for x in out_words)
    (job / "transcript_timed.txt").write_text(txt)
    log(f"prep done in {time.time() - t0:.0f}s -> edit {job/'beats.json'} (from beats.suggest.json)")


# ------------------------------------------------------------------ composition
def font_face():
    css = []
    for fam, f, wt, st in (("Boska", "boska_400i.ttf", 400, "italic"), ("Satoshi", "satoshi_300.ttf", 300, "normal"),
                           ("Satoshi", "satoshi_500.ttf", 500, "normal"), ("Tanker", "tanker_400.ttf", 400, "normal"),
                           ("Cabinet", "cabinet-grotesk_900.ttf", 900, "normal")):
        p = FONTS / f
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode()
            css.append(f"@font-face{{font-family:'{fam}';src:url(data:font/ttf;base64,{b64}) format('truetype');font-weight:{wt};font-style:{st};}}")
    return "\n".join(css)


def img_uri(path, maxw=700):
    import cv2
    im = cv2.imread(str(path))
    if im is None: sys.exit(f"image not found: {path}")
    if im.shape[1] > maxw: im = cv2.resize(im, (maxw, int(maxw * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()


def subject_span(job, t, W):
    """(left, right) x of the person at time t, from the matte (fractions of width)."""
    import cv2
    cap = cv2.VideoCapture(str(Path(job) / "matte.mp4")); cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read(); cap.release()
    if not ok: return 0.4, 0.6
    m = (f[..., 0] > 128).mean(0); cols = np.where(m > 0.02)[0]
    return (cols.min() / f.shape[1], cols.max() / f.shape[1]) if len(cols) else (0.4, 0.6)


def side_x(job, t, W, width_frac):
    """Centre x (px) for an element that should sit beside the subject, in the larger free side."""
    l, r = subject_span(job, t, W)
    left_free, right_free = l, 1 - r
    if max(left_free, right_free) < width_frac * 0.6: return W / 2      # no room: behind is fine
    return (left_free / 2 if left_free > right_free else r + right_free / 2) * W


MONEY = re.compile(r"^\$?\d[\d,.]*[%kKmM]?$|^(free|half|percent|dollars?)$", re.I)
CAPSTYLE = {"hormozi": dict(maxw=3, maxc=16), "luxe": dict(maxw=4, maxc=26), "clean": dict(maxw=3, maxc=19)}


def caption_groups(words, cfg, beats):
    st = cfg.get("style", "hormozi"); lim = CAPSTYLE[st]
    busy = [(b["at"] - 0.1, b["at"] + b.get("dur", 2.2)) for b in beats if b["type"] in ("reveal", "counter", "measure")]
    emph = {w.lower() for w in cfg.get("emphasis", [])}
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w); txt = " ".join(x["w"] for x in cur)
        gap = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 9
        if len(cur) >= lim["maxw"] or len(txt) >= lim["maxc"] or w["w"][-1:] in ".?!," or gap >= 0.15:
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    out = []
    for g in groups:
        s0, e0 = g[0]["s"], g[-1]["e"]
        if any(a < e0 and s0 < b for a, b in busy): continue
        toks = []
        for x in g:
            core = re.sub(r"[^\w$%'-]", "", x["w"])
            low = core.lower()
            kind = ("money" if (MONEY.match(core) or low in NUMWORDS) else
                    "emph" if (low in emph or any(e in low.split("-") for e in emph)) else "")
            toks.append((x["w"].strip(" ,.") if st == "hormozi" else x["w"].strip(), kind))
        out.append(dict(s=s0, e=e0, toks=toks))
    for i in range(len(out) - 1):  # hold until the next group if the gap is short (no flicker)
        if out[i + 1]["s"] - out[i]["e"] < 0.35: out[i]["e"] = out[i + 1]["s"]
    return out


def build_captions(words, cfg, beats, W, H):
    st = cfg.get("style", "hormozi"); P = H >= W; u = H / 100 if P else H / 100 * 1.3
    groups = caption_groups(words, cfg, beats); els, tl, sync = [], [], []
    y = cfg.get("y", 0.60 if P else 0.80) * H
    for k, g in enumerate(groups):
        gid = f"cap{k}"; inner = []
        for t, kind in g["toks"]:
            t = t.upper() if st == "hormozi" else t
            cls = {"money": "cm", "emph": "ce"}.get(kind, "")
            inner.append(f'<span class="cw {cls}">{t}</span>')
        tilt = (4 if k % 8 == 3 else -4 if k % 8 == 7 else 0) if st == "hormozi" else 0
        els.append(f'<div class="capg cap-{st}" id="{gid}" style="top:{y:.0f}px"><div class="capi" style="transform:rotate({tilt}deg)">{" ".join(inner)}</div></div>')
        s0, e0 = g["s"], g["e"]
        if st == "hormozi":
            tl.append(f'tl.fromTo("#{gid}",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.2,ease:"back.out(2.6)"}},{s0:.3f});')
        elif st == "luxe":
            tl.append(f'tl.set("#{gid}",{{opacity:1}},{s0:.3f});')
            tl.append(f'tl.fromTo("#{gid} .cw",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:0.13,stagger:0.067}},{s0:.3f});')
        else:
            tl.append(f'tl.fromTo("#{gid}",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.1,ease:"power2.out"}},{s0:.3f});')
        tl.append(f'tl.to("#{gid}",{{opacity:0,duration:0.08,ease:"power2.in"}},{max(s0 + 0.1, e0 - 0.08):.3f});')
        tl.append(f'tl.set("#{gid}",{{opacity:0,visibility:"hidden"}},{e0:.3f});')
        kinds = {kd for _, kd in g["toks"]}
        if "money" in kinds: sync.append(dict(t=round(s0, 3), ev="cap_money"))
        elif "emph" in kinds: sync.append(dict(t=round(s0, 3), ev="cap_emph"))
    css = f"""
  .capg{{position:absolute;left:0;width:100%;text-align:center;opacity:0;}} .capi{{display:inline-block;padding:0 4%;}}
  .cap-hormozi{{font-family:Tanker,Impact,sans-serif;font-size:{5.6 * u:.0f}px;line-height:1.02;color:#fff;letter-spacing:.01em;
     text-shadow:0 0 {0.9 * u:.0f}px rgba(0,0,0,.95),0 0 {1.8 * u:.0f}px rgba(0,0,0,.7),0 {0.3 * u:.0f}px 0 #000;}}
  .cap-hormozi .cm{{color:#22E37A;font-size:1.22em;}} .cap-hormozi .ce{{color:#FFE14A;font-size:1.15em;}}
  .cap-luxe{{font-family:Satoshi,sans-serif;font-weight:300;font-size:{4.4 * u:.0f}px;color:rgba(255,255,255,.95);text-shadow:0 2px 16px rgba(0,0,0,.45);}}
  .cap-luxe .cm,.cap-luxe .ce{{font-family:Boska,serif;font-style:italic;font-size:1.45em;color:#cfe6ff;}}
  .cap-clean{{font-family:Satoshi,sans-serif;font-weight:500;font-size:{3.6 * u:.0f}px;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.6);}}
  .cap-clean .cm,.cap-clean .ce{{color:#FFE14A;}}
"""
    windows = [(max(0, g["s"] - 0.05), g["e"] + 0.15) for g in groups]
    return els, tl, sync, css, windows


def build(job, beats_cfg, layer, W, H, D):
    """layer = 'back' (behind subject) or 'front'. Returns (html, sync_points)."""
    P = H >= W
    u = H / 100 if P else H / 100 * 1.25   # type unit
    els, tl, sync = [], [], []
    accent = beats_cfg.get("accent", ["#9cc8ff", "#3d7bd9"])
    for i, b in enumerate(beats_cfg["beats"]):
        typ, t, dur = b["type"], b["at"], b.get("dur", 2.2)
        y = b.get("y", 0.30 if P else 0.40) * H
        out_t = t + dur
        is_front = typ in ("search",) or b.get("front")
        if (layer == "front") != bool(is_front): continue
        bid = f"b{i}"
        if typ == "reveal":
            small = b.get("small", ""); big = b["big"]
            words = "".join(f'<span class="sw">{x}&nbsp;</span>' for x in small.split())
            letters = "".join(f'<span class="bl">{"&nbsp;" if c == " " else c}</span>' for c in big)
            bs = b.get("size", 15 if P else 17) * u
            els.append(f'<div class="grp" id="{bid}" style="top:{y - bs * 0.9:.0f}px"><div class="small">{words}</div>'
                       f'<div class="big" style="font-size:{bs:.0f}px">{letters}</div></div>')
            tl.append(f'tl.set("#{bid}",{{opacity:1}},{t:.3f});')
            tl.append(f'tl.fromTo("#{bid} .sw",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:0.13,stagger:0.067,ease:"power2.out"}},{t:.3f});')
            tb = t + 0.12 + 0.067 * len(small.split())
            tl.append(f'tl.fromTo("#{bid} .bl",{{opacity:0,y:{bs * 0.25:.0f},filter:"blur(10px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:0.55,stagger:0.045,ease:"expo.out"}},{tb:.3f});')
            tl.append(f'tl.to("#{bid}",{{opacity:0,filter:"blur(8px)",duration:0.22,ease:"power2.in"}},{out_t:.3f});')
            sync += [dict(t=round(t, 3), ev="small_in"), dict(t=round(tb + 0.05, 3), ev="big_rise"), dict(t=round(out_t, 3), ev="exit")]
        elif typ == "counter":
            frm, to = int(b.get("frm", 0)), int(b["to"])
            vals = list(range(frm, to + 1)) if to - frm <= 12 else [round(frm + (to - frm) * k / 10) for k in range(11)]
            ns = b.get("size", 24 if P else 26) * u
            nums = "".join(f'<span class="num" id="{bid}n{k}">{v}</span>' for k, v in enumerate(vals))
            small = b.get("small", ""); label = b.get("label", "")
            cx = b.get("x", None); cx = cx * W if cx is not None else side_x(job, t + 0.3, W, 0.25)
            gw = W * 0.34; cx = min(max(cx, gw / 2 + 0.05 * W), W - gw / 2 - 0.05 * W)   # keep inside 90% action-safe
            els.append(f'<div class="grp" id="{bid}" style="top:{y - ns * 0.55:.0f}px;left:{cx - gw / 2:.0f}px;width:{gw:.0f}px"><div class="small cs">{small}</div>'
                       f'<div class="numwrap" style="font-size:{ns:.0f}px;height:{ns * 1.0:.0f}px">{nums}</div><div class="small cl">{label}</div></div>')
            tl.append(f'tl.fromTo("#{bid}",{{opacity:0,scale:0.92}},{{opacity:1,scale:1,duration:0.35,ease:"expo.out"}},{t:.3f});')
            tick = min(0.12, 0.9 / max(1, len(vals) - 1))
            for k in range(len(vals)):
                tk = t + 0.1 + k * tick
                if k: tl.append(f'tl.set("#{bid}n{k - 1}",{{opacity:0}},{tk:.3f});')
                tl.append(f'tl.set("#{bid}n{k}",{{opacity:1}},{tk:.3f});')
                sync.append(dict(t=round(tk, 3), ev="tick" if k < len(vals) - 1 else "count_land"))
            tl.append(f'tl.fromTo("#{bid}n{len(vals) - 1}",{{scale:1.12}},{{scale:1,duration:0.3,ease:"back.out(2)"}},{t + 0.1 + (len(vals) - 1) * tick:.3f});')
            tl.append(f'tl.to("#{bid}",{{opacity:0,filter:"blur(8px)",duration:0.22,ease:"power2.in"}},{out_t:.3f});')
            sync.append(dict(t=round(out_t, 3), ev="exit"))
        elif typ == "measure":
            ns = b.get("size", 20 if P else 22) * u; lw = b.get("width", 0.62) * W
            cx = b.get("x", None); cx = cx * W if cx is not None else side_x(job, t + 0.3, W, 0.32)
            gw = max(lw * 1.1, W * 0.36); cx = min(max(cx, gw / 2 + 0.05 * W), W - gw / 2 - 0.05 * W)
            els.append(f'<div class="grp" id="{bid}" style="top:{y - ns * 0.6:.0f}px;left:{cx - gw / 2:.0f}px;width:{gw:.0f}px"><div class="numwrap" style="font-size:{ns:.0f}px;height:{ns:.0f}px">'
                       f'<span class="num" style="opacity:1">{b["value"]}</span></div><div class="mline" style="width:{lw:.0f}px"><i class="l"></i><i class="r"></i></div>'
                       f'<div class="small">{b.get("label", "")}</div></div>')
            tl.append(f'tl.fromTo("#{bid}",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.45,ease:"expo.out"}},{t:.3f});')
            tl.append(f'tl.fromTo("#{bid} .mline",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power3.inOut"}},{t + 0.15:.3f});')
            tl.append(f'tl.to("#{bid}",{{opacity:0,filter:"blur(8px)",duration:0.22,ease:"power2.in"}},{out_t:.3f});')
            sync += [dict(t=round(t + 0.45, 3), ev="line_draw"), dict(t=round(out_t, 3), ev="exit")]
        elif typ == "search":
            text = b["text"]; sy = b.get("y", 0.62 if P else 0.70) * H; sw = (0.72 if P else 0.42) * W
            chars = "".join(f'<span class="ch" id="{bid}c{k}">{"&nbsp;" if c == " " else c}</span>' for k, c in enumerate(text))
            els.append(f'<div class="search" id="{bid}" style="top:{sy:.0f}px;width:{sw:.0f}px;left:{(W - sw) / 2:.0f}px">'
                       f'<span class="mag">&#9906;</span><span class="q">{chars}<span class="caret" id="{bid}k">|</span></span><span class="btn">Search</span></div>')
            tl.append(f'tl.fromTo("#{bid}",{{opacity:0,y:30,scale:0.9}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(1.6)"}},{t:.3f});')
            per = min(0.07, 1.2 / max(1, len(text)))
            for k in range(len(text)):
                tk = t + 0.35 + k * per
                tl.append(f'tl.set("#{bid}c{k}",{{display:"inline"}},{tk:.3f});')
                if k % 2 == 0: sync.append(dict(t=round(tk, 3), ev="key"))
            te = t + 0.35 + len(text) * per + 0.15
            tl.append(f'tl.fromTo("#{bid} .btn",{{scale:1}},{{scale:0.9,duration:0.08,yoyo:true,repeat:1}},{te:.3f});')
            sync.append(dict(t=round(te, 3), ev="click"))
            tl.append(f'tl.to("#{bid}",{{opacity:0,y:-20,duration:0.2,ease:"power2.in"}},{out_t:.3f});')
        elif typ == "cards":
            imgs = b["imgs"]; cw = b.get("w", 0.30 if P else 0.18) * W
            for k, im in enumerate(imgs):
                p = Path(im); p = p if p.is_absolute() else Path(job) / p
                ang = (-14 + 28 * k / max(1, len(imgs) - 1)) if len(imgs) > 1 else 0
                cx = W / 2 + (k - (len(imgs) - 1) / 2) * cw * 0.85
                els.append(f'<div class="pcard" id="{bid}p{k}" style="left:{cx - cw / 2:.0f}px;top:{y - cw * 0.6:.0f}px;width:{cw:.0f}px;'
                           f'height:{cw * 1.2:.0f}px;background-image:url({img_uri(p)})"></div>')
                tk = t + k * 0.09
                tl.append(f'tl.fromTo("#{bid}p{k}",{{opacity:0,y:120,rotation:{ang * 2:.0f},scale:0.7}},{{opacity:1,y:0,rotation:{ang:.0f},scale:1,duration:0.6,ease:"expo.out"}},{tk:.3f});')
                sync.append(dict(t=round(tk + 0.08, 3), ev="card_fly"))
                tl.append(f'tl.to("#{bid}p{k}",{{opacity:0,y:-40,duration:0.22,ease:"power2.in"}},{out_t + k * 0.04:.3f});')
        elif typ == "chart":
            pts = b.get("points", [0.2, 0.35, 0.3, 0.55, 0.5, 0.8, 0.95]); cw = W * 0.9; ch = H * (0.16 if P else 0.25)
            poly = " ".join(f"{k / (len(pts) - 1) * cw:.0f},{(1 - v) * ch:.0f}" for k, v in enumerate(pts))
            area = f"0,{ch:.0f} " + poly + f" {cw:.0f},{ch:.0f}"
            els.append(f'<div class="chart" id="{bid}" style="left:{W * 0.05:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;height:{ch:.0f}px">'
                       f'<div class="reveal" id="{bid}r"><svg width="{cw:.0f}" height="{ch:.0f}"><defs><linearGradient id="g{bid}" x1="0" y1="0" x2="0" y2="1">'
                       f'<stop offset="0" stop-color="{accent[0]}" stop-opacity=".55"/><stop offset="1" stop-color="{accent[1]}" stop-opacity="0"/></linearGradient></defs>'
                       f'<polygon points="{area}" fill="url(#g{bid})"/><polyline points="{poly}" fill="none" stroke="{accent[0]}" stroke-width="4"/></svg></div>'
                       f'<div class="small chartl">{b.get("label", "")}</div></div>')
            tl.append(f'tl.set("#{bid}",{{opacity:1}},{t:.3f});')
            tl.append(f'tl.fromTo("#{bid}r",{{width:0}},{{width:{cw:.0f},duration:0.9,ease:"power2.inOut"}},{t:.3f});')
            tl.append(f'tl.to("#{bid}",{{opacity:0,duration:0.22,ease:"power2.in"}},{out_t:.3f});')
            sync += [dict(t=round(t + 0.45, 3), ev="line_draw"), dict(t=round(out_t, 3), ev="exit")]
    capcss = ""
    if layer == "front" and beats_cfg.get("captions"):
        words = json.loads((Path(job) / "words.json").read_text())
        ce, ct, cs, capcss, _ = build_captions(words, beats_cfg["captions"], beats_cfg["beats"], W, H)
        els += ce; tl += ct; sync += cs
    css = capcss + f"""
  {font_face()}
  *{{margin:0;padding:0;box-sizing:border-box;}}
  html,body{{width:{W}px;height:{H}px;overflow:hidden;background:transparent;}}
  #root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:transparent;font-family:Satoshi,Inter,sans-serif;}}
  .grp{{position:absolute;left:0;width:100%;text-align:center;opacity:0;}}
  .small{{font-family:Satoshi,Inter,sans-serif;font-weight:300;color:rgba(255,255,255,.92);font-size:{4.2 * u:.0f}px;letter-spacing:-.01em;
         text-shadow:0 2px 14px rgba(0,0,0,.35);}}
  .big{{font-family:Boska,serif;font-style:italic;font-weight:400;line-height:.95;letter-spacing:-.02em;margin-top:-{1.2 * u:.0f}px;
       background:linear-gradient(180deg,{accent[0]} 0%,{accent[1]} 100%);-webkit-background-clip:text;background-clip:text;color:transparent;
       filter:drop-shadow(0 4px 18px rgba(20,40,90,.35));}}
  .big .bl{{display:inline-block;background:inherit;-webkit-background-clip:text;background-clip:text;color:transparent;}}
  .numwrap{{position:relative;font-family:Satoshi,Inter,sans-serif;font-weight:500;line-height:1;}}
  .num{{position:absolute;left:0;width:100%;text-align:center;opacity:0;letter-spacing:-.04em;
       background:linear-gradient(180deg,#ffffff 0%,{accent[0]} 45%,{accent[1]} 100%);-webkit-background-clip:text;background-clip:text;color:transparent;}}
  .cs{{margin-bottom:{0.5 * u:.0f}px;}} .cl{{margin-top:{1.0 * u:.0f}px;}}
  .mline{{position:relative;height:2px;background:{accent[0]};margin:{1.2 * u:.0f}px auto {0.8 * u:.0f}px;transform-origin:50% 50%;}}
  .mline i{{position:absolute;top:-{0.8 * u:.0f}px;width:2px;height:{1.6 * u:.0f}px;background:{accent[0]};}} .mline .l{{left:0}} .mline .r{{right:0}}
  .search{{position:absolute;display:flex;align-items:center;gap:{1.2 * u:.0f}px;padding:{1.1 * u:.0f}px {1.6 * u:.0f}px;border-radius:999px;
          background:rgba(245,247,252,.94);box-shadow:0 10px 40px rgba(0,0,0,.35);opacity:0;font-family:Satoshi,Inter,sans-serif;}}
  .search .mag{{color:#8a93a6;font-size:{3 * u:.0f}px;}} .search .q{{flex:1;color:#1c2333;font-size:{2.9 * u:.0f}px;font-weight:500;white-space:nowrap;}}
  .search .ch{{display:none;}} .search .caret{{color:#3d7bd9;font-weight:300;}}
  .search .btn{{background:linear-gradient(180deg,#5b9cff,#2f6fe0);color:#fff;font-weight:500;font-size:{2.3 * u:.0f}px;padding:{0.6 * u:.0f}px {1.4 * u:.0f}px;border-radius:999px;}}
  .pcard{{position:absolute;opacity:0;border-radius:{1.4 * u:.0f}px;background-size:cover;background-position:center;box-shadow:0 18px 50px rgba(0,0,0,.45);
         border:2px solid rgba(255,255,255,.85);}}
  .chart{{position:absolute;opacity:0;}} .chart .reveal{{overflow:hidden;height:100%;}} .chartl{{position:absolute;right:0;top:-{5 * u:.0f}px;}}
"""
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<style>{css}</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-width="{W}" data-height="{H}" data-duration="{D:.3f}" data-motion-blur="on" data-motion-blur-shutter="180">
{chr(10).join(els)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
  const tl = gsap.timeline({{ paused: true }});
  {chr(10).join("  " + s for s in tl)}
  tl.set({{}}, {{}}, {D:.3f});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
  tl.seek(0);
</script></body></html>"""
    return html, sync


def windows_for(cfg, layer, D, pre=0.15, post=0.5, merge=0.6, job=None):
    """Time ranges where this layer shows anything; rendering only these is the main speed win."""
    ws = []
    for b in cfg["beats"]:
        front = b["type"] in ("search",) or b.get("front")
        if (layer == "front") != bool(front): continue
        extra = 0.04 * len(b.get("imgs", []))
        ws.append([max(0.0, b["at"] - pre), min(D, b["at"] + b.get("dur", 2.2) + post + extra)])
    if layer == "front" and cfg.get("captions") and job is not None:
        words = json.loads((Path(job) / "words.json").read_text())
        ws += [list(w) for w in build_captions(words, cfg["captions"], cfg["beats"], 1920, 1080)[4]]
    ws.sort(); out = []
    for w in ws:
        if out and w[0] - out[-1][1] < merge: out[-1][1] = max(out[-1][1], w[1])
        else: out.append(w)
    return [(round(a, 3), round(b, 3)) for a, b in out]


def render_layer(job, name, html, windows, workers=4):
    proj = Path(job) / f"hf_{name}"; (proj / "assets").mkdir(parents=True, exist_ok=True)
    gs = next((c for c in [HERE.parent / "assets/gsap.min.js", Path.cwd() / "node_modules/gsap/dist/gsap.min.js"] if c.exists()), None)
    if not gs: sys.exit("gsap.min.js missing: put it in viral-edit/assets/")
    shutil.copy(gs, proj / "assets/gsap.min.js")
    (proj / "index.html").write_text(html)
    outs = []
    for k, (a, b) in enumerate(windows):
        out = Path(job) / f"layer_{name}_{k}.mov"
        r = subprocess.run(["node", str(HF_CLI), "render", "--format", "mov", "-w", str(workers), "--start", f"{a}", "--end", f"{b}",
                            "-o", str(out)], cwd=proj, capture_output=True, text=True)
        if r.returncode or not out.exists(): sys.exit(f"layer {name} window {a}-{b} failed:\n{(r.stdout + r.stderr)[-2000:]}")
        outs.append((a, out))
    return outs


GRADES = {
    "cool": "eq=contrast=1.05:saturation=0.88:gamma=1.12:brightness=0.02,colorbalance=rs=-0.05:gs=0.0:bs=0.07:rm=-0.03:bm=0.04:rh=-0.02:bh=0.03",
    "warm": "eq=contrast=1.05:saturation=1.02,colorbalance=rs=0.04:bs=-0.04:rm=0.03:bm=-0.03",
    "none": "null",
}

SFX_MAP = {  # event -> (sound key, anchor, gain dB, +frames after picture)
    "small_in": ("pop", "peak", -22, 1), "big_rise": ("whoosh", "peak", -16, 0), "tick": ("click", "onset", -20, 1),
    "count_land": ("pop", "peak", -12, 1), "line_draw": ("whoosh", "peak", -18, 0), "key": ("click", "onset", -24, 1),
    "click": ("click", "onset", -12, 1), "card_fly": ("whoosh", "peak", -18, 0),
    "cap_money": ("cash", "peak", -12, 1), "cap_emph": ("pop", "peak", -16, 1),
}


def cmd_render(a):
    job = Path(a.job); t0 = time.time()
    cfg = json.loads((job / "beats.json").read_text())
    W, H = probe_wh(job / "base.mp4"); D = dur_of(job / "base.mp4")
    sync_all = []; layers = {}
    for layer in ("back", "front"):
        html, sync = build(job, cfg, layer, W, H, D); sync_all += sync
        wins = windows_for(cfg, layer, D, job=job)
        if wins:
            log(f"{layer}: rendering {len(wins)} window(s), {sum(b - a for a, b in wins):.1f}s of {D:.1f}s")
            layers[layer] = render_layer(job, layer, html, wins)
    (job / "sync.json").write_text(json.dumps(sorted(sync_all, key=lambda s: s["t"]), indent=0))
    log(f"layers done in {time.time() - t0:.0f}s; compositing")
    grade = GRADES[a.grade or cfg.get("grade", "cool")]
    ins = ["-i", str(job / "base.mp4"), "-i", str(job / "matte.mp4")]
    fc = [f"[0:v]{grade},split=2[g1][g2]", "[1:v]format=gray,scale=%d:%d[m]" % (W, H), "[g2][m]alphamerge[person]"]
    cur = "[g1]"; idx = 2; n = 0

    def stack(layer):
        nonlocal cur, idx, n
        for off, f in layers.get(layer, []):
            ins.extend(["-itsoffset", f"{off}", "-i", str(f)])
            fc.append(f"{cur}[{idx}:v]overlay=0:0:format=auto:eof_action=pass[o{n}]"); cur = f"[o{n}]"; idx += 1; n += 1
    stack("back")
    fc.append(f"{cur}[person]overlay=0:0:format=auto[p0]"); cur = "[p0]"
    stack("front")
    fc.append(f"{cur}format=yuv420p[v]")
    pic = job / "picture.mp4"
    sh(["ffmpeg", "-y", "-v", "error"] + ins + ["-filter_complex", ";".join(fc), "-map", "[v]", "-c:v", "libx264", "-preset", "medium",
                                                "-crf", "17", "-an", "-movflags", "+faststart", str(pic)])
    # audio
    import sfx as S
    voice = job / "voice.wav"; sh(["ffmpeg", "-y", "-v", "error", "-i", str(job / "base.mp4"), "-vn", "-ac", "1", "-ar", "48000", str(voice)])
    cues = []; sounds = {}
    sd = Path(a.sfx) if a.sfx else None
    if sd and sd.exists():
        for k in ("whoosh", "pop", "click", "riser", "impact", "cash"):
            fs = sorted(sd.glob(f"{k}*.mp3"))
            if fs: sounds.update({f"{k}{j}": str(f) for j, f in enumerate(fs)})
        rot = {}
        for e in json.load(open(job / "sync.json")):
            m = SFX_MAP.get(e["ev"])
            if not m: continue
            fam = [s for s in sounds if s.startswith(m[0])]
            if not fam: continue
            r = rot.get(m[0], 0); rot[m[0]] = r + 1
            cues.append(dict(t=e["t"] + m[3] / FPS, sound=fam[r % len(fam)], anchor=m[1], gain=m[2], pre=0.06 if m[1] == "peak" else None,
                             pitch=[0, 1, -1, 2][r % 4] * (0.6 if m[0] == "whoosh" else 1)))
    cfgmix = dict(sounds=sounds, cues=cues)
    (job / "cues.json").write_text(json.dumps(cfgmix, indent=0))
    out = Path(a.out or job / "final.mp4")
    cmd = [sys.executable, str(SKILLS / "sfx-mastery/scripts/sfx.py"), "mix", str(job / "cues.json"), "--voice", str(voice),
           "--video", str(pic), "--out", str(out)] + (["--vocal-chain"] if not a.no_vocal_chain else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    log(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
    log(f"done in {time.time() - t0:.0f}s -> {out}  ({len(cues)} SFX cues)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("src"); p.add_argument("--job", required=True)
    p.add_argument("--vertical", action="store_true"); p.add_argument("--lang"); p.add_argument("--whisper", default="small")
    p.add_argument("--no-tighten", action="store_true")
    r = sp.add_parser("render"); r.add_argument("job"); r.add_argument("--sfx"); r.add_argument("--grade", choices=list(GRADES))
    r.add_argument("--out"); r.add_argument("--no-vocal-chain", action="store_true")
    a = ap.parse_args()
    cmd_prep(a) if a.cmd == "prep" else cmd_render(a)


if __name__ == "__main__":
    main()
