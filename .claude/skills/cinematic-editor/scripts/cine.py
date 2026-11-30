#!/usr/bin/env python3
"""cine.py: the editor's pipeline on an ingested project: think (brief + plan) -> render from originals -> grade ->
master -> QC -> retention map -> report, with every stage timed.

  python3 cine.py plan --project P [--aroll CLIP] --emotion confidence [--platform reels] [--max 45] [--export auto|1080_vertical|...]
                      [--no-crop] [--keep-takes]                      -> P/plans/edit_plan.json + P/plans/edl.json + brief.md
  python3 cine.py run  --project P [--plan P/plans/edit_plan.json] [--allow-upscale]   -> P/exports/<name>.mp4 + report

The plan is a DRAFT for the editor (Claude) to review against the decision rule in SKILL.md: open edit_plan.json, check
each decision's "why", change anything, then run. Graphics/captions (viral.py / HyperFrames) are added on the graded
result when the brief calls for them.
"""
import argparse, json, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from medialib import Workspace, run, hms
import numpy as np

FILLER = {"um", "uh", "erm", "uhm", "hmm", "like,"}
STOP = set("the a an and or but so to of in on at for with is are was were be been it this that you i we they he she my your our "
           "their just really very get got go going gonna can will would do does did not no yes yeah okay ok what up hey bro".split())


def tokens(t): return re.findall(r"[a-z0-9']+", t.lower())


def drop_retakes(segs):
    """When a line is restarted, keep the LAST take: an earlier segment whose opening words reappear later is a blooper/false start."""
    keep = []
    for i, s in enumerate(segs):
        head = tokens(s["text"])[:5]
        later = [x for x in segs[i + 1:] if x["s"] - s["e"] < 40]
        rep = any(len(head) >= 3 and sum(1 for w in head if w in tokens(x["text"])[:8]) / len(head) >= 0.6 for x in later)
        (keep.append(s) if not rep else None)
    return keep


def speech_runs(words, segs, gap=0.45, pad=0.08):
    """Tight A-roll pieces: words inside kept segments, split at pauses > gap, fillers removed."""
    ok = [w for w in words if any(s["s"] - 0.05 <= w["s"] <= s["e"] + 0.05 for s in segs) and w["w"].strip(" ,.!?").lower() not in FILLER]
    runs, cur = [], []
    for w in ok:
        if cur and w["s"] - cur[-1]["e"] > gap: runs.append(cur); cur = []
        cur.append(w)
    if cur: runs.append(cur)
    return [dict(s=round(max(0, r[0]["s"] - pad), 3), e=round(r[-1]["e"] + pad, 3), text=" ".join(x["w"] for x in r)) for r in runs]


def choose_preset(emotion, E, luma):
    P = json.loads((HERE.parent / "presets/color-presets.json").read_text())["presets"]
    skipped = []
    for c in E["color"]:
        p = P[c]; dark_look = p["correct"].get("mid_y", 0.42) < 0.36
        if luma is not None and luma < 0.2 and dark_look:
            skipped.append(c); continue   # dark looks on dark phone footage turn to mud (preset's own do_not_use_when)
        return c, (f"{emotion} preset; skipped {', '.join(skipped)} (dark look on dark footage, median luma {luma:.2f})" if skipped else f"primary {emotion} preset")
    return E["color"][0], "fallback"


def plan(a):
    ws = Workspace(a.project)
    E = json.loads((HERE.parent / "presets/emotions.json").read_text())["emotions"]
    if a.emotion not in E: sys.exit(f"unknown emotion {a.emotion}; options: {', '.join(E)}")
    em = E[a.emotion]
    clips = ws.media(where="kind='video' and status in ('ok','warn') and analyzed=1")
    if a.aroll: ar = ws.media(a.aroll)
    else:   # the clip with the most speech is the A-roll
        sp = {r["media_id"]: r["speech_s"] or 0 for r in ws.db.execute("select media_id, speech_s from audio")}
        ar = max(clips, key=lambda m: sp.get(m["id"], 0))
    words = [dict(r) for r in ws.db.execute("select s,e,w from words where media_id=? order by s", (ar["id"],))]
    segs = [dict(r) for r in ws.db.execute("select s,e,text from segments where media_id=? order by s", (ar["id"],))]
    if not words: sys.exit(f"{ar['name']} has no transcript; run ingest.py audio first")
    keep = a.keep_takes or bool(re.search(r"blooper|keep (the )?(takes|mistakes|outtakes)|personality", (a.instruction or "").lower()))
    kept = segs if keep else drop_retakes(segs)
    dropped = [s for s in segs if s not in kept]
    lo = em["asl"][0]
    gap = 0.30 if lo <= 1.0 else 0.45 if lo <= 2.0 else 0.65 if lo <= 3.0 else 0.95   # slow emotions keep breaths and pauses
    runs = speech_runs(words, kept, gap=gap, pad=0.08 if gap < 0.6 else 0.18)
    total = sum(r["e"] - r["s"] for r in runs)
    # export + framing
    vertical = a.platform in ("reels", "tiktok", "shorts", "universal_vertical")
    # 1) baked-in black bars (a vertical video inside a landscape frame, letterboxing): detect and remove them first
    precrop, cw_, ch_ = None, ar["disp_w"], ar["disp_h"]
    cd = run(["ffmpeg", "-v", "info", "-ss", f"{(ar['duration'] or 4) * 0.4:.2f}", "-i", ar["path"], "-t", "4", "-vf", "cropdetect=24:2:0", "-an", "-f", "null", "-"]).stderr
    m_ = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", cd)
    if m_:
        w_, h_, x_, y_ = map(int, m_[-1])
        if w_ * h_ < 0.93 * cw_ * ch_ and w_ > 64 and h_ > 64:
            precrop, cw_, ch_ = f"{w_}:{h_}:{x_}:{y_}", w_, h_
    content_vertical = ch_ > cw_
    # 2) never crop footage that is already framed for the target; "don't crop" keeps the footage's own orientation
    if a.no_crop and a.export == "auto": vertical = content_vertical
    auto_keep = False
    if vertical and cw_ > ch_ and a.export == "auto" and not a.no_crop and (ch_ * 9 / 16) < 1080 / 1.5:
        # a vertical crop of this footage would be blown up > 1.5x: keep the original framing instead of destroying it
        vertical, auto_keep = False, True
    exp = a.export if a.export != "auto" else ("1080_vertical" if vertical else "1080_landscape")
    target_ar = 9 / 16 if exp.endswith("vertical") else 16 / 9
    already = abs((cw_ / ch_) - target_ar) / target_ar < 0.12
    src_landscape = cw_ > ch_
    reframe = "fit" if (a.no_crop or already or auto_keep) else "center"
    why_frame = ("creator rule: don't crop (export follows the footage's orientation)" if a.no_crop else
                 f"kept the original framing: a 9:16 crop of {cw_}x{ch_} would be only {ch_ * 9 / 16:.0f}px wide (blown up {1080 / (ch_ * 9 / 16):.1f}x). "
                 "Upload the 4K original or vertical footage for a sharp vertical edit" if auto_keep else
                 "footage is already framed for this format: no crop" if already else
                 "subject-aware crop (person centre per piece, from pose)" if vertical and src_landscape else "full frame")
    ex_w, ex_h = (1080, 1920) if exp.endswith("vertical") else (1920, 1080)
    if exp.startswith("4k"): ex_w, ex_h = ex_w * 2, ex_h * 2
    small_source = (reframe == "fit") and min(ex_w / cw_, ex_h / ch_) > 1.001   # no native option exists: the source itself is smaller
    if small_source:
        why_frame += (f"; source is only {cw_}x{ch_}: the {ex_w}x{ex_h} export upscales it x{min(ex_w / cw_, ex_h / ch_):.1f} (platforms want >= 720p). "
                      "Upload the camera original for a sharper result")
    if precrop: why_frame += f"; removed baked-in black bars ({ar['disp_w']}x{ar['disp_h']} -> {cw_}x{ch_})"
    if vertical and src_landscape and not (a.no_crop or already or auto_keep):
        crop_w = ar["disp_h"] * 9 / 16
        if crop_w < 1080:
            why_frame += f"; WARNING: a 9:16 crop of {ar['disp_w']}x{ar['disp_h']} is only {crop_w:.0f}px wide -> upscale to 1080. Shoot 4K or vertical, or use --no-crop"
    # b-roll per long run
    import footage
    used, broll, t = set(), [], 0.0
    asl_max = em["asl"][1]
    edl_clips = []
    for r in runs:
        d = r["e"] - r["s"]
        rf = reframe
        if reframe == "center" and src_landscape and vertical and not precrop:   # subject-aware crop: follow the person, not the frame centre
            n = max(3, min(30, int(d) + 1)); pts = []
            for k in range(n):
                tt = r["s"] + 0.15 + (d - 0.3) * k / (n - 1)
                f = ws.out("cache/frames", f"rf_{ar['id']}_{tt:08.2f}.jpg")
                if f.exists() or footage.grab(ar["analysis_src"] or ar["path"], tt, f, 640, bool(ar["hdr"]) and not ar["proxy_path"]):
                    x = footage.subject_x(f)
                    if x is not None: pts.append([round(tt - r["s"], 3), x])
            if len(pts) >= 2 and np.ptp([x for _, x in pts]) > 0.06:
                xs = np.array([x for _, x in pts]); xs = np.array([np.median(xs[max(0, i - 1):i + 2]) for i in range(len(xs))])   # despike
                for i in range(1, len(xs)): xs[i] = xs[i - 1] + np.clip(xs[i] - xs[i - 1], -0.06, 0.06)                         # <= 6% of width per sample: no whip
                rf = [[t_, round(float(x), 3)] for (t_, _), x in zip(pts, xs)]
            elif pts: rf = f"x={float(np.median([x for _, x in pts])):.3f}"
        clip = dict(media=ar["id"], **{"in": r["s"], "out": r["e"]}, reframe=rf)
        if small_source: clip["upscale_ok"] = True
        if precrop: clip["precrop"] = precrop
        if em["asl"][0] < 3 and len(edl_clips) % 2 == 1: clip["punch"] = 1.12   # alternate punch-ins hide the jump cuts
        edl_clips.append(clip)
        if d > asl_max * 1.5:
            kw = " ".join(w for w in tokens(r["text"]) if w not in STOP and len(w) > 3)
            res = footage.search(ws, kw, k=12)["results"] if kw else []
            res = sorted(res, key=lambda x: -sum(1 for w in kw.split() if w in " ".join(str(v) for v in (x.get("descr"), x.get("file"))).lower()))
            for x in res:
                sh = ws.db.execute("select * from shots where id=?", (x["shot"],)).fetchone()
                if sh["media_id"] == ar["id"] or sh["id"] in used or sh["dup_of"]: continue
                vis = " ".join(str(sh[k] or "") for k in ("descr", "objects", "subjects", "tags", "location")).lower()
                if not any(w in vis for w in kw.split()): continue          # must match what is SEEN, not only what is said
                if sh["transcript"] and len(set(tokens(sh["transcript"])) & set(tokens(r["text"]))) > 4: continue   # an alternate take, not b-roll
                bd = round(min(3.0, max(1.2, em["asl"][0] * 1.5), sh["e"] - sh["s"] - 0.2, d - 1.0), 2)
                if bd < 1.0: continue
                at = round(t + min(0.8, d * 0.25), 3)
                broll.append(dict(media=sh["media_id"], **{"in": round(sh["s"] + 0.1, 3)}, dur=bd, at=at, reframe="center",
                                  why=f"matches '{kw[:40]}' ({x['file']} {x['timecode']})")); used.add(sh["id"]); break
        t += d
    luma = ws.db.execute("select avg(luma) from shots where media_id=?", (ar["id"],)).fetchone()[0]
    preset, why_p = choose_preset(a.emotion, em, luma)
    plan = dict(name=f"{Path(ar['name']).stem}_{a.emotion}", emotion=a.emotion, platform=a.platform, export=exp,
                structure="hook -> stakes -> proof -> payoff -> CTA (offer/education default; edit if the story differs)",
                aroll=ar["name"], duration=round(total, 2), max_duration=a.max,
                decisions=[dict(what=("kept every take (bloopers open the video)" if keep else f"keep the last take of restarted lines; dropped {len(dropped)} segment(s)"),
                                why="instruction asks for bloopers/personality" if keep else "bloopers/false starts end with the clean take",
                                dropped=[s["text"][:60] for s in dropped]),
                           dict(what=f"tighten pauses > {gap:.2f} s, remove fillers -> {len(runs)} piece(s), {total:.1f}s", why=f"{a.emotion}: ASL {em['asl']}s; {em['silence']}"),
                           dict(what=f"{len(broll)} b-roll cutaway(s)", why="sentences longer than 1.5x the ASL ceiling get a picture change; face kept on each sentence start"),
                           dict(what=f"framing: {reframe}, export {exp}", why=why_frame),
                           dict(what=f"grade: {preset}", why=why_p),
                           dict(what=f"captions: style {em['captions']}", why="emotion engine; per-sentence upgrades only on hook/number/payoff"),
                           dict(what=f"music: {em['music']}", why="music brief; fit with music.py fit --payoff"),
                           dict(what=f"silence: {em['silence']}", why="restraint: 1-3 silences per video")],
                color_preset=preset, caption_style=em["captions"][0], music=em["music"], transitions=em["transitions"],
                finish=dict(captions=a.captions, style=a.caption_style, sfx=a.sfx, music=a.music, instruction=a.instruction))
    if a.max and total > a.max: plan["decisions"].append(dict(what=f"OVER LENGTH: {total:.1f}s > {a.max}s", why="choose which lines to cut; the planner never drops content silently"))
    edl = dict(timeline=dict(fps=30), clips=edl_clips, broll=broll)
    ws.out("plans", "edit_plan.json").write_text(json.dumps(plan, indent=1)); ws.out("plans", "edl.json").write_text(json.dumps(edl, indent=1))
    brief = ws.out("plans", "brief.md")
    if not brief.exists():
        brief.write_text((HERE.parent / "templates/creative-brief.md").read_text().replace("{{emotion}}", a.emotion).replace("{{platform}}", a.platform)
                         .replace("{{aroll}}", ar["name"]).replace("{{hook}}", runs[0]["text"][:120] if runs else ""))
    print(f"plan: {ar['name']} -> {len(runs)} pieces, {total:.1f}s, {len(broll)} b-roll, export {exp}, grade {preset}")
    for d in plan["decisions"]: print(f"  - {d['what']}  [{d['why']}]")
    print(f"review {ws.root / 'plans/edit_plan.json'} and edl.json, then: cine.py run --project {ws.root}")


MUSIC_STRATEGY = {**{k: "luxury" for k in ("luxury", "desire", "calm", "awe")},
                  **{k: "emotional" for k in ("sadness", "nostalgia", "hope", "intimacy", "loneliness", "trust")},
                  **{k: "trailer" for k in ("suspense", "tension", "fear", "pride")}}


def plan_montage(a):
    """Music-led montage (no dialogue): best shots, ordered as a story, cut on the music grid for the emotion."""
    ws = Workspace(a.project); import music, footage
    E = json.loads((HERE.parent / "presets/emotions.json").read_text())["emotions"]; em = E[a.emotion]
    mt = ws.media(a.music)
    if not mt: sys.exit(f"music {a.music} is not in the project: ingest it first")
    M = music.analyze(mt["path"]); strategy = MUSIC_STRATEGY.get(a.emotion, "montage")
    target = min(a.max, M["duration"] - 1)
    start = music.best_window(M, target)
    cuts = [0.0] + [c for c in music.cuts(M, strategy, target, start)["cuts"] if c < target - 0.4] + [target]
    lo, hi = em["asl"]
    merged = [0.0]   # honour the emotion's shot length: merge grid slots shorter than ASL min
    for c in cuts[1:]:
        if c - merged[-1] >= lo * 0.9 or c == target: merged.append(c)
    if a.query: pool = [ws.db.execute("select * from shots where id=?", (x["shot"],)).fetchone() for x in footage.search(ws, a.query, k=60)["results"]]
    else: pool = list(ws.db.execute("select * from shots where dup_of is null order by score desc"))
    pool = [dict(s) for s in pool if s and (s["e"] - s["s"]) >= 1.0 and not s["dup_of"]]
    vertical_ = a.platform in ("reels", "tiktok", "shorts", "universal_vertical"); W_ = 1080 if (a.export in ("auto",) or a.export.startswith("1080")) else 2160
    allm = {m["id"]: m for m in ws.media()}
    def native(sh):   # can this shot fill the export frame without upscaling?
        m = allm[sh["media_id"]]; w, h = m["disp_w"] or 0, m["disp_h"] or 0
        cw = min(w, h * 9 / 16) if vertical_ else min(w, h * 16 / 9)
        return cw >= W_ * 0.98
    nat = [s_ for s_ in pool if native(s_)]
    if len(nat) >= 3: pool = nat
    else: print(f"warning: only {len(nat)} shot(s) are native at this export; the montage will need --allow-upscale or a smaller export")
    if len(pool) < 3: sys.exit("not enough usable shots for a montage (need >= 3 analysed, non-duplicate shots >= 1 s)")
    opener = max(pool, key=lambda s: (s["score"] or 0) + (0.2 if s["shot_size"] in ("EWS", "WS", "ECU") else 0)); pool.remove(opener)
    closer = max(pool, key=lambda s: s["score"] or 0); pool.remove(closer)
    middle = sorted(pool, key=lambda s: (s["motion"] or 0) + (s["score"] or 0))   # escalate toward the end
    seq = [opener] + middle + [closer]
    slots = list(zip(merged, merged[1:]))
    if len(seq) < len(slots): seq = seq[:-1] + (middle * 4)[: len(slots) - len(seq)] + [closer]
    seq = seq[: len(slots) - 1] + [closer]
    clips, used = [], []
    mids = {m["id"]: m for m in ws.media()}
    vertical = a.platform in ("reels", "tiktok", "shorts", "universal_vertical")
    for (t0, t1), sh in zip(slots, seq):
        d = t1 - t0; mm = mids[sh["media_id"]]
        mid = (sh["s"] + sh["e"]) / 2; i0 = max(sh["s"] + 0.05, min(mid - d / 2, sh["e"] - d - 0.05))
        sp = 1.0
        if sh["e"] - sh["s"] < d + 0.1:   # shot too short for the slot: slow it (never below 0.5x), else it will hold short
            sp = max(0.5, (sh["e"] - sh["s"] - 0.1) / d); i0 = sh["s"] + 0.05
        land = mm["disp_w"] > mm["disp_h"]
        clips.append(dict(media=sh["media_id"], **{"in": round(i0, 3), "out": round(i0 + d * sp, 3)}, speed=round(sp, 3), audio=False,
                          reframe="center" if (vertical and land) else "fit", why=f"shot #{sh['id']} score {sh['score']:.2f} {sh['shot_size']} {sh['cam_move'][:20]}"))
    exp = a.export if a.export != "auto" else ("1080_vertical" if vertical else "1080_landscape")
    luma = float(np.mean([s["luma"] or 0.3 for s in seq]))
    preset, why_p = choose_preset(a.emotion, em, luma)
    edl = dict(timeline=dict(fps=30), clips=clips, broll=[], audio=[dict(media=mt["id"], at=0, **{"in": round(start, 3)}, gain_db=0, role="music")])
    plan = dict(name=f"montage_{a.emotion}", emotion=a.emotion, platform=a.platform, export=exp, mode="montage", duration=round(target, 2),
                structure="music: intro -> build -> drop -> outro; images escalate; strongest image opens, second strongest closes",
                decisions=[dict(what=f"music {mt['name']}: {M['bpm']} BPM, window from {start:.2f}s, strategy '{strategy}'", why=STRATEGY_NOTE(strategy)),
                           dict(what=f"{len(clips)} shots on the {strategy} grid (slots >= {lo}s)", why=f"{a.emotion} ASL {em['asl']}s"),
                           dict(what=f"opener #{opener['id']}, closer #{closer['id']}", why="strongest image first (hook), second strongest last (resolve/loop)"),
                           dict(what=f"grade: {preset}", why=why_p), dict(what="no captions (no speech)", why="type only for a claim/CTA if the brief has one")],
                color_preset=preset, caption_style=None, music=em["music"], transitions=em["transitions"],
                finish=dict(captions="none", style="auto", sfx=getattr(a, "sfx", "on"), music="none", instruction=getattr(a, "instruction", "")))
    ws.out("plans", "edit_plan.json").write_text(json.dumps(plan, indent=1)); ws.out("plans", "edl.json").write_text(json.dumps(edl, indent=1))
    print(f"montage plan: {len(clips)} shots, {target:.1f}s on {mt['name']} ({M['bpm']} BPM, {strategy}), grade {preset}")
    for d_ in plan["decisions"]: print(f"  - {d_['what']}  [{d_['why']}]")


def STRATEGY_NOTE(s):
    import music
    return music.STRATEGY[s]["note"]


def run_pipeline(a):
    ws = Workspace(a.project); T = {}
    P = json.loads(Path(a.plan or ws.root / "plans/edit_plan.json").read_text())
    edl = json.loads((ws.root / "plans/edl.json").read_text())
    name = P["name"]; tmpd = ws.out("renders/tmp", name); tmpd.mkdir(parents=True, exist_ok=True)
    import conform
    t = time.time()
    raw = conform.conform(ws, edl, str(ws.root / "renders/tmp" / name / "conform.mp4"), P["export"], allow_upscale=a.allow_upscale)
    if raw is None: sys.exit("conform stopped (see warnings): fix framing/export or pass --allow-upscale")
    T["conform_from_originals"] = time.time() - t
    t = time.time(); graded = tmpd / "graded.mp4"
    cut_t, acc = [], 0.0
    for c in edl["clips"][:-1]:
        acc += (float(c["out"]) - float(c["in"])) / float(c.get("speed", 1.0)); cut_t.append(round(acc, 3))
    for b in edl.get("broll", []): cut_t += [round(float(b["at"]), 3), round(float(b["at"]) + float(b["dur"]), 3)]
    r = subprocess.run([sys.executable, str(HERE / "color.py"), "grade", str(raw), str(graded), "--preset", P["color_preset"], "--no-qc", "--input", "rec709",
                        "--cuts", ",".join(map(str, sorted(set(cut_t))))], capture_output=True, text=True)
    if r.returncode: sys.exit("grade failed: " + r.stderr[-600:])
    T["grade"] = time.time() - t
    # creative finishing: captions, sound design, music (FFmpeg + Python only: same on every OS)
    t = time.time()
    import finish as fin
    fx = P.get("finish", {})
    finished = tmpd / "finished.mov"
    rep = fin.finish(ws, graded, finished, P, edl, captions=fx.get("captions", "keywords"), style=fx.get("style", "auto"),
                     sfx=fx.get("sfx", "on"), music=fx.get("music", "auto"), instruction=fx.get("instruction", ""))
    P["finish_report"] = rep
    (ws.root / "plans/edit_plan.json").write_text(json.dumps(P, indent=1))
    print(f"finish: {len(rep['cards'])} caption card(s) [{rep['captions']}/{rep['style']}], {len(rep['sfx'])} sound(s): "
          + ", ".join(f"{e['kind']}@{e['at']:.2f}s" for e in rep["sfx"][:12]) + (f"; music {rep['music']['file']}" if rep.get("music") else "; no music file in the project"))
    for c in rep["cards"]: print(f"   caption {c['s']:6.2f}-{c['e']:6.2f}s  {c['text']}")
    graded = finished
    T["captions_sound_music"] = time.time() - t
    t = time.time(); final = ws.out("exports", f"{name}.mp4")
    dur_g = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(graded)]).stdout)
    meas = subprocess.run(["ffmpeg", "-v", "info", "-i", str(graded), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
          f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,afade=t=out:st={max(0, dur_g - 1.0):.2f}:d=1.0")
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(graded), "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(final)])
    if r.returncode: sys.exit("master failed: " + r.stderr[-400:])
    T["loudness_master"] = time.time() - t
    t = time.time()
    plat = P.get("platform") if P.get("platform") in json.loads((HERE.parent / "presets/delivery.json").read_text())["profiles"] else None
    if "landscape" in P.get("export", ""): plat = "youtube_landscape"   # judge a 16:9 export by 16:9 rules
    excl = ",".join(f"{b['at']}-{b['at'] + b['dur']}" for b in edl.get("broll", []))
    q = subprocess.run([sys.executable, str(HERE / "qc.py"), str(final), *(["--platform", plat] if plat else []), "--ref", str(raw),
                        *(["--exclude", excl] if excl else []), "--plan", str(ws.root / "plans/edit_plan.json"), "--json", str(final) + ".qc.json"], capture_output=True, text=True)
    T["qc"] = time.time() - t
    print("\n".join(l for l in q.stdout.splitlines() if l.startswith("[FAIL]") or l.startswith("[WARN]") or l.startswith("QC:")))
    (tmpd / "timings.json").write_text(json.dumps(T))
    t = time.time()
    style = "luxury" if P["emotion"] in ("luxury", "calm", "awe") else "emotional" if P["emotion"] in ("sadness", "loneliness", "intimacy", "nostalgia") else \
            "fast" if P["emotion"] in ("urgency", "motivation", "playfulness", "anger", "energy") else "standard"
    subprocess.run([sys.executable, str(HERE / "report.py"), "make", "--final", str(final), "--plan", str(ws.root / "plans/edit_plan.json"),
                    "--brief", str(ws.root / "plans/brief.md"), "--timings", str(tmpd / "timings.json"), "--style", style,
                    "--out", str(ws.root / "exports" / f"{name}.report.md")], capture_output=True, text=True)
    T["report+retention"] = time.time() - t
    print(f"final: {final}\nreport: {ws.root / 'exports' / (name + '.report.md')}\ntimings: " + ", ".join(f"{k} {v:.0f}s" for k, v in T.items()) + f"  total {sum(T.values()) / 60:.1f} min")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan"); p.add_argument("--project", required=True); p.add_argument("--aroll"); p.add_argument("--emotion", default="confidence")
    p.add_argument("--platform", default="reels"); p.add_argument("--max", type=float, default=60); p.add_argument("--export", default="auto")
    p.add_argument("--no-crop", action="store_true"); p.add_argument("--keep-takes", action="store_true")
    for x in (p,):
        x.add_argument("--captions", default="keywords", choices=["keywords", "full", "none"]); x.add_argument("--caption-style", default="auto", choices=["auto", "punch", "luxe", "clean"])
        x.add_argument("--sfx", default="on", choices=["on", "off"]); x.add_argument("--music", default="auto"); x.add_argument("--instruction", default="")
    m = sp.add_parser("montage"); m.add_argument("--project", required=True); m.add_argument("--music", required=True); m.add_argument("--emotion", default="luxury")
    m.add_argument("--platform", default="reels"); m.add_argument("--max", type=float, default=20); m.add_argument("--export", default="auto"); m.add_argument("--query")
    m.add_argument("--sfx", default="on", choices=["on", "off"]); m.add_argument("--instruction", default="")
    r = sp.add_parser("run"); r.add_argument("--project", required=True); r.add_argument("--plan"); r.add_argument("--allow-upscale", action="store_true")
    a = ap.parse_args(); {"plan": plan, "montage": plan_montage, "run": run_pipeline}[a.cmd](a)


if __name__ == "__main__":
    main()
