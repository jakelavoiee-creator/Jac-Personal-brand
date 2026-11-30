#!/usr/bin/env python3
"""footage.py: visual analysis, the searchable footage index, contact sheets, annotation and natural-language search.

Big files are never sent anywhere. Local processing decodes a small analysis stream (proxy, or the original scaled down
on decode) and extracts numbers plus a few representative stills. Claude looks at the contact sheets (images of a few
KB each) and writes the semantic descriptions back into the index.

  python3 footage.py analyze  --project P [--clip ID] [--force]
  python3 footage.py sheets   --project P               # contact sheets per clip + an overview sheet
  python3 footage.py todo     --project P               # shots still lacking a description (with their sheet paths)
  python3 footage.py annotate --project P notes.json    # [{"shot": 12, "descr": "...", "subjects": "...", "objects": "...",
                                                        #   "mood": "...", "location": "...", "tags": "..."}]
  python3 footage.py search   --project P "find a close-up of the watch" [--k 8] [--json]
  python3 footage.py show     --project P [--clip ID]   # shot table

What is measured (numbers) vs described (Claude's vision): measured = cuts, shot length, camera move (pan/tilt/push/
roll/handheld), subject motion and direction, exposure, contrast, warmth, saturation, clipping, sharpness, people count,
shot size (from pose), duplicates (perceptual hash), quality score. Described = subjects, objects, location, mood,
what happens. Search uses both, and says when a query needs descriptions that don't exist yet.
"""
import argparse, json, math, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np
os.environ.setdefault("GLOG_minloglevel", "2"); os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from medialib import Workspace, run, hms, fnum

AW = 256                     # analysis width (px)


def sample_rate(dur):
    """Intelligent sampling: dense on short clips, sparse on long ones. Cut boundaries are refined at full rate later."""
    return 10.0 if dur <= 120 else 6.0 if dur <= 900 else 3.0


def decode(src, fps, w=AW, start=None, dur=None, hdr=False):
    vf = [f"fps={fps}"] if fps else []
    if hdr: vf += ["zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt709", "tonemap=hable:desat=0", "zscale=t=bt709:m=bt709:r=tv"]
    vf += [f"scale={w}:-2:flags=area", "format=bgr24"]
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start:.3f}"] if start is not None else []) + ["-i", str(src)] + \
          (["-t", f"{dur:.3f}"] if dur else []) + ["-map", "0:v:0", "-vf", ",".join(vf), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p


def dims(src):
    js = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation", "-of", "json", str(src)]).stdout)
    s = js["streams"][0]; w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd: rot = int(fnum(sd["rotation"], 0))
    if abs(rot) % 180 == 90: w, h = h, w
    return w, h


def analyze_clip(ws, m, force=False):
    import cv2
    src = m["analysis_src"] or m["proxy_path"] or m["path"]
    hdr = bool(m["hdr"]) and src == m["path"]            # proxies are already tone-mapped
    dur = m["duration"] or 0; fps = sample_rate(dur)
    sw, sh = dims(src); ah = int(round(AW * sh / sw / 2) * 2)
    fsz = AW * ah * 3
    p = decode(src, fps, AW, hdr=hdr)
    prev_g = None; prev_h = None; rows = []; i = 0
    feat_params = dict(maxCorners=150, qualityLevel=0.01, minDistance=8, blockSize=7)
    while True:
        buf = p.stdout.read(fsz)
        if len(buf) < fsz: break
        f = np.frombuffer(buf, np.uint8).reshape(ah, AW, 3); g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [24, 16], [0, 180, 0, 256]); cv2.normalize(hist, hist, 1, 0, cv2.NORM_L1)
        y = g.astype(np.float32) / 255
        b, gg, r = [f[..., k].astype(np.float32) for k in range(3)]
        small = cv2.resize(g, (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        row = dict(t=i / fps, pix=0.0, luma=float(np.median(y)), p2=float(np.percentile(y, 2)), p98=float(np.percentile(y, 98)),
                   clip=float((y > 0.98).mean()), crush=float((y < 0.02).mean()), warm=float((r - b).mean() / 255),
                   sat=float(hsv[..., 1].mean() / 255), sharp=float(cv2.Laplacian(g, cv2.CV_32F).var()), cut=0.0,
                   tx=0.0, ty=0.0, sc=1.0, rot=0.0, resid=0.0, sdx=0.0)
        if prev_g is not None:
            row["cut"] = float(cv2.compareHist(prev_h, hist, cv2.HISTCMP_BHATTACHARYYA))
            row["pix"] = float(np.abs(small - prev_s).mean())
            pts = cv2.goodFeaturesToTrack(prev_g, mask=None, **feat_params)
            if pts is not None and len(pts) >= 8:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, pts, None, winSize=(21, 21), maxLevel=3)
                good0, good1 = pts[st.ravel() == 1], nxt[st.ravel() == 1]
                if len(good0) >= 8:
                    M, inl = cv2.estimateAffinePartial2D(good0, good1, method=cv2.RANSAC, ransacReprojThreshold=2.0)
                    if M is not None:
                        sc = float(math.hypot(M[0, 0], M[1, 0]))
                        ctr = np.array([AW / 2, ah / 2]); tc = M[:, :2] @ ctr + M[:, 2] - ctr   # translation of the frame centre
                        row.update(tx=float(tc[0]) / AW, ty=float(tc[1]) / ah, sc=sc,
                                                                               rot=float(math.degrees(math.atan2(M[1, 0], M[0, 0]))))
                        pred = (good0.reshape(-1, 2) @ M[:, :2].T) + M[:, 2]
                        res = good1.reshape(-1, 2) - pred
                        mag = np.linalg.norm(res, axis=1); out = mag > 1.5
                        row["resid"] = float(np.mean(mag) / AW)
                        row["sdx"] = float(res[out, 0].mean() / AW) if out.sum() >= 4 else 0.0   # subject motion direction
        rows.append(row); prev_g, prev_h, prev_s = g, hist, small; i += 1
    p.wait()
    if not rows: raise RuntimeError("no frames decoded")
    # ---- cuts: adaptive threshold, then refine to the exact frame at full rate
    c = np.array([r["cut"] for r in rows]); thr = max(0.30, float(np.median(c) + 6 * (np.median(np.abs(c - np.median(c))) + 1e-3)))
    px = np.array([r["pix"] for r in rows]); w = int(fps)                 # pixel cue: a spike vs the local (+-1 s) level
    loc = np.array([np.median(px[max(1, k - w):k + w + 1]) for k in range(len(px))])
    spike = (px > np.maximum(0.06, loc * 4)) & (np.array([r["resid"] for r in rows]) > 0.004)
    hist_cut = c > thr
    cand = [k for k in range(1, len(c)) if (hist_cut[k] or spike[k]) and px[k] >= px[max(0, k - 1)] and px[k] >= px[min(len(px) - 1, k + 1)]]
    cuts = []
    for k in cand:
        t = rows[k]["t"]
        if cuts and t - cuts[-1] < 0.4: continue
        cuts.append(refine_cut(src, t - 1 / fps, 2 / fps + 0.04, hdr) or t)
    bounds = [0.0] + cuts + [dur or rows[-1]["t"] + 1 / fps]
    shots = []
    for si, (s, e) in enumerate(zip(bounds, bounds[1:])):
        R = [r for r in rows if s + 0.05 <= r["t"] < e - 0.05] or [min(rows, key=lambda r: abs(r["t"] - (s + e) / 2))]
        shots.append(summarize(R, s, e, fps, si))
    return shots, rows


def refine_cut(src, start, span, hdr):
    import cv2
    start = max(0.0, start); p = decode(src, None, 64, start, span, hdr)
    sw, sh = dims(src); h = int(round(64 * sh / sw / 2) * 2); fsz = 64 * h * 3
    frames = []
    while True:
        b = p.stdout.read(fsz)
        if len(b) < fsz: break
        frames.append(np.frombuffer(b, np.uint8).reshape(h, 64, 3).astype(np.float32))
    p.wait()
    if len(frames) < 2: return None
    d = [np.abs(frames[k] - frames[k - 1]).mean() for k in range(1, len(frames))]
    k = int(np.argmax(d)) + 1
    vfps = fnum(json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "json", str(src)]).stdout)["streams"][0]["avg_frame_rate"], 30)
    return round(start + k / vfps, 3)


def summarize(R, s, e, fps, idx):
    A = lambda k: np.array([r[k] for r in R])
    tx, ty, sc, rot = A("tx"), A("ty"), A("sc"), A("rot")
    vx, vy = float(np.median(tx) * fps), float(np.median(ty) * fps)          # frame-widths per second
    zoom = float((np.prod(np.clip(sc, 0.8, 1.25)) ** (1 / max(1, len(sc)))) ** fps - 1)   # relative scale change / s
    roll = float(np.median(rot) * fps)
    hp = lambda x: x - np.convolve(x, np.ones(5) / 5, "same") if len(x) >= 5 else x * 0
    shake = float(np.sqrt(np.mean(hp(tx) ** 2 + hp(ty) ** 2)) * 100)
    move = []
    # image content moving left (tx<0) means the camera pans right = the view travels left -> right
    sx = float(np.mean(np.sign(tx) == np.sign(np.median(tx)))) if len(tx) else 0     # consistency of direction
    sy = float(np.mean(np.sign(ty) == np.sign(np.median(ty)))) if len(ty) else 0
    if abs(vx) > 0.02 and sx > 0.7: move.append("pan-right (view travels left to right)" if vx < 0 else "pan-left (view travels right to left)")
    if abs(vy) > 0.03 and sy > 0.7: move.append("tilt-down" if vy < 0 else "tilt-up")
    if abs(zoom) > 0.03: move.append("push-in" if zoom > 0 else "pull-out")
    if abs(roll) > 2: move.append("roll")
    move.append("handheld" if shake > 0.35 else "")
    move = [x for x in move if x]
    cam = ", ".join(move) if move and move != ["handheld"] else ("handheld, otherwise static" if move else "static (locked-off)")
    motion = float(np.median(A("resid")) * fps * 100)
    sdx = float(np.median(A("sdx")) * fps * 100)
    luma, con = float(np.median(A("luma"))), float(np.median(A("p98") - A("p2")))
    warm, sat = float(np.median(A("warm"))), float(np.median(A("sat")))
    light = []
    light.append("low-key" if luma < 0.25 and con > 0.5 else "high-key" if luma > 0.62 else "dark" if luma < 0.18 else "mid-key")
    light.append("flat" if con < 0.4 else "contrasty" if con > 0.8 else "")
    light.append("warm" if warm > 0.06 else "cool" if warm < -0.04 else "neutral")
    light.append("desaturated" if sat < 0.15 else "vivid" if sat > 0.45 else "")
    sharp = float(np.median(A("sharp")))
    best = R[int(np.argmax([r["sharp"] * (1 - min(1, abs(r["tx"]) * 50)) for r in R]))]["t"]
    return dict(idx=idx, s=round(s, 3), e=round(e, 3), cam_move=cam, cam_dx=round(vx, 3), cam_dy=round(vy, 3), cam_zoom=round(zoom, 3),
                cam_roll=round(roll, 2), shake=round(shake, 3), motion=round(motion, 2), subj_dx=round(sdx, 2), luma=round(luma, 3), contrast=round(con, 3),
                warmth=round(warm, 3), sat=round(sat, 3), clip_hi=round(float(np.max(A("clip"))), 4), crush=round(float(np.max(A("crush"))), 4),
                sharp=round(sharp, 1), light=" ".join(x for x in light if x), best_t=best)


def rep_times(sh):
    """Adaptive density: 1 still for a short static shot, up to 5 for long or moving ones; the sharpest sample is kept."""
    d = sh["e"] - sh["s"]
    n = 1 + (d > 3) + (d > 8) + (d > 20) + ("pan" in sh["cam_move"] or "push" in sh["cam_move"] or sh["motion"] > 3)
    n = min(5, n)
    if n == 1: return [round(min(max(sh["best_t"], sh["s"] + 0.1), sh["e"] - 0.05), 3)]
    return [round(sh["s"] + d * (k + 0.5) / n, 3) for k in range(n)]


def grab(src, t, out, w=480, hdr=False):
    pre = max(0.0, t - 2.0)
    vf = (["zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt709", "tonemap=hable:desat=0", "zscale=t=bt709:m=bt709:r=tv"] if hdr else []) + [f"scale={w}:-2"]
    r = run(["ffmpeg", "-y", "-v", "error", "-ss", f"{pre:.3f}", "-i", str(src), "-ss", f"{t - pre:.3f}", "-frames:v", "1", "-vf", ",".join(vf), "-q:v", "3", str(out)])
    return r.returncode == 0 and Path(out).exists()


_POSE = None
def people(img_path):
    """Person count and shot size from body landmarks (works with faces turned away)."""
    global _POSE
    try:
        import mediapipe as mp, cv2
        if _POSE is None:
            import reel
            from mediapipe.tasks.python import vision, BaseOptions
            _POSE = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=reel.model("pose")), num_poses=4,
                                                                                         min_pose_detection_confidence=0.5))
        im = cv2.cvtColor(cv2.imread(str(img_path)), cv2.COLOR_BGR2RGB)
        res = _POSE.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
        P = res.pose_landmarks or []
        if not P: return 0, "no person"
        def sz(L):
            vis = lambda k: L[k].visibility > 0.5 and 0 <= L[k].y <= 1 and 0 <= L[k].x <= 1
            ys = [l.y for l in L if l.visibility > 0.5]; body = (max(ys) - min(ys)) if ys else 0
            eye_y = (L[2].y + L[5].y) / 2; sh_y = (L[11].y + L[12].y) / 2; head = abs(sh_y - eye_y) * 1.5
            if vis(23) or vis(24):                       # hips in frame: medium or wider
                if not (vis(25) or vis(26)): return "MS", head
                if not (vis(27) or vis(28)): return "MLS", head
                return ("WS" if body > 0.45 else "EWS"), head
            if head > 0.5: return "ECU", head
            if head > 0.28 or not (vis(11) or vis(12)): return "CU", head
            return "MCU", head
        sizes = sorted((sz(L) for L in P), key=lambda x: -x[1])
        return len(P), sizes[0][0]
    except Exception as e:
        return None, f"unknown ({type(e).__name__})"


def subject_x(img_path):
    """Horizontal centre (0..1) of the most prominent person (pose landmarks: nose, shoulders), or None."""
    people(img_path)   # ensures the pose model is loaded
    try:
        import mediapipe as mp, cv2
        im = cv2.cvtColor(cv2.imread(str(img_path)), cv2.COLOR_BGR2RGB)
        P = _POSE.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im)).pose_landmarks or []
        if not P: return None
        def span(L): ys = [l.y for l in L if l.visibility > 0.5]; return (max(ys) - min(ys)) if ys else 0
        L = max(P, key=span)
        xs = [L[k].x for k in (0, 11, 12) if L[k].visibility > 0.5]
        return float(np.clip(np.median(xs), 0, 1)) if xs else None
    except Exception:
        return None


def dhash(img_path):
    import cv2
    g = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
    if g is None: return None
    s = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA); bits = (s[:, 1:] > s[:, :-1]).flatten()
    return "%016x" % int("".join("1" if b else "0" for b in bits), 2)


def score(sh, size, persons, sharp_rank):
    expo = 1 - min(1, abs(sh["luma"] - 0.42) / 0.35) - min(0.5, sh["clip_hi"] * 10) - min(0.5, sh["crush"] * 5)
    stab = 1 - min(1, sh["shake"] / 1.2)
    smooth_move = 1.0 if ("pan" in sh["cam_move"] or "push" in sh["cam_move"] or "pull" in sh["cam_move"]) and sh["shake"] < 0.5 else 0.0
    dur = sh["e"] - sh["s"]
    return round(0.30 * sharp_rank + 0.25 * expo + 0.20 * stab + 0.10 * smooth_move + 0.10 * min(1, sh["contrast"] / 0.7) + 0.05 * (1 if dur > 1.2 else 0), 3)


def analyze_all(ws, clip=None, force=False):
    clips = [ws.media(clip)] if clip else ws.media(where="kind='video' and status in ('ok','warn')")
    for m in clips:
        if m["analyzed"] and not force:
            continue
        t0 = time.time()
        try:
            shots, rows = analyze_clip(ws, m, force)
        except Exception as e:
            ws.log(f"  analysis FAIL {m['name']}: {e} (continuing)"); continue
        src = m["analysis_src"] or m["proxy_path"] or m["path"]; hdr = bool(m["hdr"]) and src == m["path"]
        ws.db.execute("delete from shots where media_id=?", (m["id"],))
        words = ws.db.execute("select s,e,w from words where media_id=? order by s", (m["id"],)).fetchall()
        for sh in shots:
            ts = rep_times(sh); thumbs = []
            for t in ts:
                o = ws.out("cache/thumbs", f"{m['id']}_{sh['idx']:03d}_{t:08.2f}.jpg")
                if o.exists() or grab(src, t, o, 480, hdr): thumbs.append(str(o))
            hero = thumbs[len(thumbs) // 2] if thumbs else None
            persons, size = people(hero) if hero else (None, "unknown")
            tr = " ".join(w["w"] for w in words if sh["s"] - 0.1 <= w["s"] < sh["e"]).strip()
            ws.db.execute("""insert into shots(media_id, idx, s, e, rep_times, thumbs, hero, persons, shot_size, motion, subj_dx, cam_move, cam_dx, cam_dy, cam_zoom,
                             cam_roll, shake, luma, contrast, warmth, sat, clip_hi, crush, sharp, light, phash, transcript)
                             values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (m["id"], sh["idx"], sh["s"], sh["e"], json.dumps(ts), json.dumps(thumbs), hero, persons, size, sh["motion"], sh["subj_dx"], sh["cam_move"],
                           sh["cam_dx"], sh["cam_dy"], sh["cam_zoom"], sh["cam_roll"], sh["shake"], sh["luma"], sh["contrast"], sh["warmth"], sh["sat"],
                           sh["clip_hi"], sh["crush"], sh["sharp"], sh["light"], dhash(hero) if hero else None, tr))
        ws.db.execute("update media set analyzed=1 where id=?", (m["id"],)); ws.db.commit()
        np.save(ws.out("cache/analysis", f"{m['id']}_curve.npy"), np.array([[r["t"], r["luma"], r["cut"], r["resid"], r["tx"], r["ty"]] for r in rows], np.float32))
        ws.log(f"  analyzed {m['name']}: {len(shots)} shot(s), {len(rows)} samples at {sample_rate(m['duration'] or 0)} fps [{time.time() - t0:.0f}s]")
    rescore(ws)


def rescore(ws):
    S = [dict(r) for r in ws.db.execute("select * from shots")]
    if not S: return
    sharp = np.array([s["sharp"] or 0 for s in S]); ranks = sharp.argsort().argsort() / max(1, len(S) - 1)
    for s, rk in zip(S, ranks):
        ws.db.execute("update shots set score=? where id=?", (score(s, s["shot_size"], s["persons"], float(rk)), s["id"]))
    # duplicates: near-identical hero frames (hamming <= 6 on 64-bit dHash) and similar duration
    H = [(s["id"], int(s["phash"], 16), s["e"] - s["s"], s["media_id"]) for s in S if s["phash"]]
    for i, (a, ha, da, ma) in enumerate(H):
        for b, hb, db_, mb in H[:i]:
            if bin(ha ^ hb).count("1") <= 6 and (ma != mb or abs(da - db_) < 1.0):
                ws.db.execute("update shots set dup_of=? where id=? and dup_of is null", (b, a)); break
    ws.db.commit()


# ------------------------------------------------------------------ index + search
SIZE_WORDS = {"ECU": "extreme close-up closeup detail macro", "CU": "close-up closeup close face", "MCU": "medium close-up talking head",
              "MS": "medium shot waist", "MLS": "medium long shot knees", "WS": "wide shot full body", "EWS": "extreme wide establishing landscape tiny figure",
              "no person": "no-person broll b-roll object environment"}


def computed_tags(s):
    t = [s["shot_size"] or "", SIZE_WORDS.get(s["shot_size"] or "", ""), s["cam_move"] or "", s["light"] or ""]
    if (s["persons"] or 0) == 1: t.append("one person alone single solo")
    if (s["persons"] or 0) >= 2: t.append("people group several")
    if (s["motion"] or 0) > 3: t.append("action movement busy")
    elif (s["motion"] or 0) < 0.6: t.append("still calm quiet")
    if (s["subj_dx"] or 0) > 0.5: t.append("subject moves left to right")
    if (s["subj_dx"] or 0) < -0.5: t.append("subject moves right to left")
    if s["dup_of"]: t.append("duplicate")
    if (s["shake"] or 0) > 0.6: t.append("shaky")
    return " ".join(x for x in t if x)


def build_index(ws):
    ws.db.execute("drop table if exists fts"); ws.db.execute(
        "create virtual table fts using fts5(shot_id unindexed, name, tags, descr, subjects, objects, mood, location, transcript, tokenize='porter unicode61')")
    for s in ws.db.execute("select shots.*, media.name as name from shots join media on media.id=shots.media_id"):
        ws.db.execute("insert into fts values(?,?,?,?,?,?,?,?,?)", (s["id"], s["name"], computed_tags(s) + " " + (s["tags"] or ""), s["descr"] or "",
                                                                    s["subjects"] or "", s["objects"] or "", s["mood"] or "", s["location"] or "", s["transcript"] or ""))
    ws.db.commit()


# query intent -> (expansion words, numeric preferences)
INTENTS = [
    (r"close[- ]?up|closeup|detail|macro", "close-up closeup detail macro ECU CU", lambda s: (s["shot_size"] in ("ECU", "CU")) * 0.4 + (s["shot_size"] == "no person") * 0.15),
    (r"\bwide\b|establishing|landscape", "wide establishing EWS WS", lambda s: (s["shot_size"] in ("WS", "EWS")) * 0.4),
    (r"cinematic", "", lambda s: (s["score"] or 0) * 0.6 + (("pan" in (s["cam_move"] or "") or "push" in (s["cam_move"] or "")) and (s["shake"] or 0) < 0.5) * 0.3 + ((s["contrast"] or 0) > 0.6) * 0.1),
    (r"lonely|alone|isolat|solitary|empty|melanchol|sad", "alone lonely empty solitary quiet single solo", lambda s: ((s["persons"] or 0) <= 1) * 0.2 + (s["shot_size"] in ("WS", "EWS", "no person")) * 0.2 + ("cool" in (s["light"] or "") or "dark" in (s["light"] or "") or "low-key" in (s["light"] or "")) * 0.2 + ((s["motion"] or 0) < 1) * 0.1),
    (r"left to right|left-to-right", "left to right pan-right", lambda s: (("pan-right" in (s["cam_move"] or "")) * 0.6 + ((s["subj_dx"] or 0) > 0.5) * 0.4)),
    (r"right to left|right-to-left", "right to left pan-left", lambda s: (("pan-left" in (s["cam_move"] or "")) * 0.6 + ((s["subj_dx"] or 0) < -0.5) * 0.4)),
    (r"camera move|moving camera|tracking|dolly|push", "pan push-in pull-out tilt", lambda s: (not (s["cam_move"] or "").startswith("static") and "otherwise static" not in (s["cam_move"] or "")) * 0.4),
    (r"static|locked|tripod", "static locked-off", lambda s: ((s["cam_move"] or "").startswith("static")) * 0.4),
    (r"opening|hook|first shot|strongest", "", lambda s: (s["score"] or 0) * 0.5 + ((s["contrast"] or 0) > 0.6) * 0.1 + (s["shot_size"] in ("EWS", "WS", "ECU", "CU")) * 0.1 + ((s["motion"] or 0) > 1.5) * 0.1),
    (r"driv|car\b|road|steering", "car driving road steering wheel dashboard vehicle highway", lambda s: (("pan" in (s["cam_move"] or "")) or (s["motion"] or 0) > 2) * 0.15),
    (r"energ|hype|fast|action", "action movement busy", lambda s: min(1, (s["motion"] or 0) / 5) * 0.3),
    (r"calm|peace|serene|slow", "calm quiet still", lambda s: ((s["motion"] or 0) < 0.8) * 0.2 + ((s["shake"] or 0) < 0.3) * 0.1),
    (r"warm|golden|sunset", "warm golden sunset", lambda s: ((s["warmth"] or 0) > 0.06) * 0.3),
    (r"dark|night|moody", "dark night low-key moody", lambda s: ((s["luma"] or 1) < 0.25) * 0.3),
    (r"talking|speaking|interview|says|talking head", "MCU talking head", lambda s: (len((s["transcript"] or "").split()) > 3) * 0.3),
]
STOP = set("for and to in on from by it is are was find a an the of with that shot shots footage clip clips me show some most which where feels feel matches match about line one any".split())


def fts_query(words):
    w = [re.sub(r"[^\w-]", "", x) for x in words]; w = [x for x in w if x and x.lower() not in STOP]
    return " OR ".join(f'"{x}"' for x in w) if w else None


def search(ws, q, k=8):
    ql = q.lower(); exp = []; prefs = []
    for pat, words, fn in INTENTS:
        if re.search(pat, ql): exp.append(words); prefs.append(fn)
    line = None
    m = re.search(r"(?:line|part|bit|where (?:i|he|she|they) (?:say|says|said|talk about))\s+(?:about\s+)?[\"']?(.+?)[\"']?$", ql)
    if m:   # "footage that matches the line about working in silence": locate the line, then find b-roll for its meaning
        phrase = m.group(1); toks = [t for t in re.findall(r"\w+", phrase) if t not in STOP]
        best = None
        for sg in ws.db.execute("select segments.*, media.name from segments join media on media.id=segments.media_id"):
            st = set(re.findall(r"\w+", sg["text"].lower())); sc = sum(1 for t in toks if t in st or any(x.startswith(t[:5]) for x in st)) / max(1, len(toks))
            if best is None or sc > best[0]: best = (sc, sg)
        if best and best[0] > 0.3: line = dict(media=best[1]["name"], media_id=best[1]["media_id"], s=best[1]["s"], e=best[1]["e"], text=best[1]["text"], match=round(best[0], 2))
        exp.append(" ".join(toks)); q = phrase
    words = re.findall(r"[\w-]+", q) + " ".join(exp).split()
    fq = fts_query(words)
    rows = {}
    if fq:
        try:
            for r in ws.db.execute("select shot_id, bm25(fts, 0, 0.5, 1.0, 3.0, 2.0, 2.5, 2.0, 1.5, 1.2) as b from fts where fts match ?", (fq,)):
                rows[int(r["shot_id"])] = -r["b"]
        except Exception: pass
    S = {s["id"]: dict(s) for s in ws.db.execute("select shots.*, media.name, media.path, media.fps_avg from shots join media on media.id=shots.media_id")}
    if line:
        lw = set(re.findall(r"\w+", line["text"].lower()))
        for sid, s in list(S.items()):   # b-roll for a line excludes every take of someone SAYING that line
            tw = set(re.findall(r"\w+", (s["transcript"] or "").lower()))
            if (s["media_id"] == line["media_id"] and s["s"] <= line["s"] < s["e"]) or (lw and len(lw & tw) / len(lw) > 0.6):
                rows.pop(sid, None); S.pop(sid)
    mx = max(rows.values()) if rows else 1
    res = []
    for sid, s in S.items():
        text = rows.get(sid, 0) / (mx or 1)
        pref = sum(fn(s) for fn in prefs)
        if not prefs and not text: continue
        if s["dup_of"]: pref -= 0.15
        res.append((round(0.6 * text + pref + 0.1 * (s["score"] or 0), 3), s))
    res.sort(key=lambda x: -x[0])
    unannot = ws.db.execute("select count(*) from shots where coalesce(annotated,0)=0").fetchone()[0]
    total = ws.db.execute("select count(*) from shots").fetchone()[0]
    qs = q.lower()
    for p_, _, _ in INTENTS: qs = re.sub(p_, " ", qs)
    semantic = [w for w in re.findall(r"[a-z]{3,}", qs) if w not in STOP]
    def has(sx, w):
        blob = " ".join(str(sx.get(k) or "") for k in ("descr", "objects", "subjects", "location", "mood", "tags", "transcript", "name")).lower()
        return re.search(rf"\b{re.escape(w[:max(4, len(w) - 2)])}", blob) is not None
    if semantic:
        hits = [(sc, sx) for sc, sx in res if any(has(sx, w) for w in semantic)]
        if hits: res = hits + [(sc * 0.3, sx) for sc, sx in res if (sc, sx) not in hits]
        else:
            res = []   # nothing in the index contains the object: say so instead of returning look-alikes
    note = None
    if semantic and not res:
        note = (f"no indexed shot contains: {', '.join(semantic)}." + (f" {unannot}/{total} shots are not described yet, so it may still be in the footage: "
                f"footage.py todo, look at the sheets, annotate, search again." if unannot else ""))
    elif semantic and unannot:
        note = (f"{unannot}/{total} shots have no visual description yet, so objects like {', '.join(semantic[:3])} can only match "
                f"file names and transcripts. Describe them first: footage.py todo, then annotate.")
    return dict(query=q, line=line, note=note, results=[dict(score=sc, shot=s["id"], file=s["name"], path=s["path"], start=s["s"], end=s["e"],
                                                         timecode=f"{hms(s['s'])}-{hms(s['e'])}", size=s["shot_size"], camera=s["cam_move"], light=s["light"],
                                                         descr=s["descr"], transcript=(s["transcript"] or "")[:120], hero=s["hero"]) for sc, s in res[:k] if sc > 0.05])


# ------------------------------------------------------------------ sheets / annotate
def sheet(tiles, out, cols=4, tw=360):
    import cv2
    ims = []
    for path, label in tiles:
        im = cv2.imread(path) if path else None
        if im is None: im = np.zeros((int(tw * 9 / 16), tw, 3), np.uint8)
        h = int(im.shape[0] * tw / im.shape[1]); im = cv2.resize(im, (tw, h))
        th = int(tw * 16 / 9) if h > tw * 1.2 else int(tw * 9 / 16)    # normalize tile height per orientation
        im = cv2.resize(im, (tw, th)) if abs(h - th) > 4 else im
        bar = np.zeros((26, tw, 3), np.uint8); cv2.putText(bar, label[:44], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        ims.append(np.vstack([im, bar]))
    if not ims: return None
    hmax = max(i.shape[0] for i in ims); ims = [np.vstack([i, np.zeros((hmax - i.shape[0], tw, 3), np.uint8)]) for i in ims]
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    grid = np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims), cols)])
    cv2.imwrite(str(out), grid, [cv2.IMWRITE_JPEG_QUALITY, 80]); return str(out)


def sheets_all(ws):
    outs = []
    for m in ws.media(where="kind='video' and analyzed=1"):
        S = ws.db.execute("select * from shots where media_id=? order by idx", (m["id"],)).fetchall()
        tiles = []
        for s in S:
            for t, p in zip(json.loads(s["rep_times"] or "[]"), json.loads(s["thumbs"] or "[]")):
                tiles.append((p, f"#{s['id']} {hms(t)[3:]} {s['shot_size']}"))
        for pg in range(0, len(tiles), 24):
            o = sheet(tiles[pg:pg + 24], ws.out("cache/sheets", f"{m['id']}_{pg // 24:02d}.jpg"))
            if o: outs.append(o)
    ov = [(dict(s)["hero"], f"{dict(s)['name'][:22]} #{s['id']}") for s in ws.db.execute(
        "select shots.hero, shots.id, media.name from shots join media on media.id=shots.media_id where shots.id in (select min(id) from shots group by media_id)")]
    if ov: outs.append(sheet(ov, ws.out("cache/sheets", "_overview.jpg"), cols=5, tw=300))
    ws.log(f"  {len(outs)} contact sheet(s) in {ws.root / 'cache/sheets'}")
    return outs


def annotate(ws, path):
    notes = json.loads(Path(path).read_text()); n = 0
    for a in notes:
        f = {k: a[k] for k in ("descr", "subjects", "objects", "mood", "location", "tags") if k in a}
        if not f: continue
        ws.db.execute(f"update shots set {', '.join(f'{k}=?' for k in f)}, annotated=1 where id=?", (*f.values(), int(a["shot"]))); n += 1
    ws.db.commit(); build_index(ws); print(f"annotated {n} shot(s); index rebuilt")


def todo(ws):
    rows = ws.db.execute("select shots.id, shots.media_id, shots.s, shots.e, shots.shot_size, shots.cam_move, shots.light, shots.hero, media.name from shots "
                         "join media on media.id=shots.media_id where coalesce(annotated,0)=0 order by media.name, shots.idx").fetchall()
    for r in rows:
        print(f"#{r['id']:4} {r['name'][:30]:30} {hms(r['s'])}-{hms(r['e'])} {r['shot_size']:9} {r['cam_move'][:34]:34} {r['light']}")
    print(f"{len(rows)} shot(s) to describe. Sheets: {ws.root / 'cache/sheets'}  (tiles are labelled #shot-id)")


def show(ws, clip=None):
    q = "select shots.*, media.name from shots join media on media.id=shots.media_id" + (" where media.id=? or media.name=?" if clip else "") + " order by media.name, idx"
    for r in ws.db.execute(q, (clip, clip) if clip else ()):
        print(f"#{r['id']:4} {r['name'][:24]:24} {hms(r['s'])}-{hms(r['e'])} {r['shot_size'] or '':9} p={r['persons']} {r['cam_move'][:30]:30} "
              f"luma {r['luma']:.2f} con {r['contrast']:.2f} {r['light']:26} score {r['score'] or 0:.2f}{' dup#' + str(r['dup_of']) if r['dup_of'] else ''}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["analyze", "sheets", "todo", "annotate", "search", "show", "index"])
    ap.add_argument("arg", nargs="?"); ap.add_argument("--project", required=True); ap.add_argument("--clip"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--k", type=int, default=8); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(); ws = Workspace(a.project)
    if a.cmd == "analyze": analyze_all(ws, a.clip, a.force); build_index(ws); sheets_all(ws)
    elif a.cmd == "sheets": print("\n".join(sheets_all(ws)))
    elif a.cmd == "todo": todo(ws)
    elif a.cmd == "annotate": annotate(ws, a.arg)
    elif a.cmd == "index": build_index(ws); print("index rebuilt")
    elif a.cmd == "show": show(ws, a.clip)
    elif a.cmd == "search":
        r = search(ws, a.arg, a.k)
        if a.json: print(json.dumps(r, indent=1)); return
        if r["line"]: print(f"line: \"{r['line']['text']}\" in {r['line']['media']} at {hms(r['line']['s'])}-{hms(r['line']['e'])} (match {r['line']['match']})")
        for x in r["results"]:
            print(f"{x['score']:.2f}  #{x['shot']} {x['file']} {x['timecode']}  {x['size']} | {x['camera']} | {x['light']}" + (f"\n      {x['descr']}" if x["descr"] else "")
                  + (f"\n      \"{x['transcript']}\"" if x["transcript"] else ""))
        if not r["results"]: print("no matches")
        if r["note"]: print("note:", r["note"])


if __name__ == "__main__":
    main()
