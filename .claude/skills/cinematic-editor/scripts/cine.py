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
    for c in E["color"]:
        p = P[c]; dark_look = p["correct"].get("mid_y", 0.42) < 0.36
        if luma is not None and luma < 0.2 and dark_look:
            continue   # dark looks on dark phone footage turn to mud (preset's own do_not_use_when)
        return c, f"first {emotion} preset compatible with footage (median luma {luma:.2f}); skipped dark looks" if luma is not None and luma < 0.2 else f"primary {emotion} preset"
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
    kept = segs if a.keep_takes else drop_retakes(segs)
    dropped = [s for s in segs if s not in kept]
    runs = speech_runs(words, kept)
    total = sum(r["e"] - r["s"] for r in runs)
    # export + framing
    vertical = a.platform in ("reels", "tiktok", "shorts", "universal_vertical")
    exp = a.export if a.export != "auto" else ("1080_vertical" if vertical else "1080_landscape")
    src_landscape = ar["disp_w"] > ar["disp_h"]
    reframe = "fit" if a.no_crop else "center"
    why_frame = "creator rule: don't crop" if a.no_crop else ("subject-aware crop (person centre per piece, from pose)" if vertical and src_landscape else "full frame")
    if vertical and src_landscape and not a.no_crop:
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
        if reframe == "center" and src_landscape and vertical:   # subject-aware crop: follow the person, not the frame centre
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
        edl_clips.append(dict(media=ar["id"], **{"in": r["s"], "out": r["e"]}, reframe=rf))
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
                decisions=[dict(what=f"keep the last take of restarted lines; dropped {len(dropped)} segment(s)", why="bloopers/false starts end with the clean take",
                                dropped=[s["text"][:60] for s in dropped]),
                           dict(what=f"tighten pauses > 0.45 s, remove fillers -> {len(runs)} piece(s), {total:.1f}s", why=f"{a.emotion} ASL target {em['asl']}s"),
                           dict(what=f"{len(broll)} b-roll cutaway(s)", why="sentences longer than 1.5x the ASL ceiling get a picture change; face kept on each sentence start"),
                           dict(what=f"framing: {reframe}, export {exp}", why=why_frame),
                           dict(what=f"grade: {preset}", why=why_p),
                           dict(what=f"captions: style {em['captions']}", why="emotion engine; per-sentence upgrades only on hook/number/payoff"),
                           dict(what=f"music: {em['music']}", why="music brief; fit with music.py fit --payoff"),
                           dict(what=f"silence: {em['silence']}", why="restraint: 1-3 silences per video")],
                color_preset=preset, caption_style=em["captions"][0], music=em["music"], transitions=em["transitions"])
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
    r = subprocess.run([sys.executable, str(HERE / "color.py"), "grade", str(raw), str(graded), "--preset", P["color_preset"], "--no-qc", "--input", "rec709"], capture_output=True, text=True)
    if r.returncode: sys.exit("grade failed: " + r.stderr[-600:])
    T["grade"] = time.time() - t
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
    excl = ",".join(f"{b['at']}-{b['at'] + b['dur']}" for b in edl.get("broll", []))
    q = subprocess.run([sys.executable, str(HERE / "qc.py"), str(final), *(["--platform", plat] if plat else []), "--ref", str(raw),
                        *(["--exclude", excl] if excl else []), "--json", str(final) + ".qc.json"], capture_output=True, text=True)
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
    r = sp.add_parser("run"); r.add_argument("--project", required=True); r.add_argument("--plan"); r.add_argument("--allow-upscale", action="store_true")
    a = ap.parse_args(); plan(a) if a.cmd == "plan" else run_pipeline(a)


if __name__ == "__main__":
    main()
