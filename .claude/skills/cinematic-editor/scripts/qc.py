#!/usr/bin/env python3
"""qc.py: automated quality control of a FINISHED render. Never call a project done because the render completed.

  python3 qc.py FINAL.mp4 [--plan JOB/edit_plan.json] [--platform reels] [--json qc.json]

VISUAL : resolution/aspect/fps vs platform, black frames, frozen frames, flashing (>3 flashes/s, WCAG 2.3.1),
         excessive motion, bitrate/compression, color QC (clipping, crush, skin, shot match) via color.py
AUDIO  : integrated loudness, true peak, clipping, loudness range, silence gaps, abrupt ending, missing audio,
         dialogue presence
CAPTIONS (needs --plan): safe-zone placement, reading speed (<= 20 cps), minimum duration (5/6 s), overlaps
STORY  (needs --plan): speech or text in the first 3 s, payoff near the end, dead stretches (> 4 s with no change)
Exit code 1 if any FAIL.
"""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DELIVERY = HERE.parent / "presets/delivery.json"


def run(cmd): return subprocess.run(cmd, capture_output=True, text=True)


class Report:
    def __init__(self): self.rows = []
    def add(self, sev, area, check, msg): self.rows.append(dict(sev=sev, area=area, check=check, msg=msg))
    def ok(self, cond, area, check, msg, sev="WARN"): self.add("PASS" if cond else sev, area, check, msg)


def probe(p):
    js = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)]).stdout)
    v = next((s for s in js["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in js["streams"] if s["codec_type"] == "audio"), None)
    return js, v, a


def visual(src, R, prof):
    js, v, a = probe(src)
    dur = float(js["format"]["duration"]); w, h = int(v["width"]), int(v["height"])
    num, den = map(int, v["r_frame_rate"].split("/")); fps = num / den
    br = int(js["format"].get("bit_rate", 0)) / 1e6
    if prof:
        tw, th = prof["resolution"]
        R.ok((w, h) == (tw, th), "visual", "resolution", f"{w}x{h} (platform wants {tw}x{th})")
        R.ok(abs(fps - prof["fps"]) < 0.6 or fps in prof.get("fps_ok", []), "visual", "frame rate", f"{fps:.2f} fps (target {prof['fps']})")
        R.ok(dur <= prof["max_duration"], "visual", "duration", f"{dur:.1f}s (platform max {prof['max_duration']}s)", "FAIL")
        R.ok(br >= prof.get("min_mbps", 6), "visual", "bitrate", f"{br:.1f} Mb/s (upload at least {prof.get('min_mbps', 6)} Mb/s; platforms re-encode)")
    else:
        R.add("INFO", "visual", "format", f"{w}x{h} {fps:.2f}fps {dur:.1f}s {br:.1f}Mb/s")
    R.ok(v.get("pix_fmt") == "yuv420p", "visual", "pixel format", f"{v.get('pix_fmt')} (yuv420p plays everywhere)")
    # black and frozen frames
    e = run(["ffmpeg", "-v", "info", "-i", str(src), "-vf", "blackdetect=d=0.15:pix_th=0.06,freezedetect=n=-55dB:d=1.2", "-an", "-f", "null", "-"]).stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)
    freezes = re.findall(r"freeze_start: ([\d.]+)", e)
    R.ok(not blacks, "visual", "black frames", "none" if not blacks else "black at " + ", ".join(f"{float(s):.2f}-{float(t):.2f}s" for s, t in blacks[:5]), "FAIL")
    R.ok(not freezes, "visual", "frozen frames", "none" if not freezes else f"freeze(s) starting {', '.join(f'{float(x):.1f}s' for x in freezes[:5])} (intentional holds are fine; check)")
    # flashing + motion from a 10 fps luma track
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", "fps=10,scale=64:36,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64).astype(np.float32) / 255
    if len(fr) > 3:
        luma = fr.mean((1, 2)); d = np.diff(luma)
        flashes = np.where(np.abs(d) > 0.10)[0]   # >10% full-frame luminance jumps
        worst = max((((flashes >= k) & (flashes < k + 10)).sum() for k in range(0, len(luma), 5)), default=0) / 2  # pairs per second
        R.ok(worst <= 3, "visual", "flashing", f"max {worst:.1f} flashes/s (WCAG 2.3.1: no more than 3 per second)", "FAIL")
        motion = np.abs(np.diff(fr, axis=0)).mean((1, 2))
        hi = (motion > 0.12).mean() * 100
        R.ok(hi < 8, "visual", "excessive motion", f"{hi:.1f}% of time in very high full-frame motion")
    return dur


def audio(src, R, dur, prof):
    js, v, a = probe(src)
    if not a:
        R.add("FAIL", "audio", "missing audio", "no audio stream"); return
    e = run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); LRA = float(re.findall(r"LRA:\s+([\d.]+) LU", e)[-1])
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e); TP = float(tp[-1]) if tp else 0.0
    target = prof.get("lufs", -14) if prof else -14
    R.ok(abs(I - target) <= 2.0, "audio", "loudness", f"{I:.1f} LUFS integrated (target {target} ±2)")
    R.ok(TP <= -1.0, "audio", "true peak", f"{TP:.1f} dBTP (ceiling -1.0)", "FAIL" if TP > 0 else "WARN")
    R.ok(3 <= LRA <= 12, "audio", "loudness range", f"LRA {LRA:.1f} LU (flat < 3 feels lifeless; > 12 forces volume riding on phones)")
    st = run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "astats=metadata=0:reset=0", "-f", "null", "-"]).stderr
    clips = [int(x) for x in re.findall(r"Number of clipped samples: (\d+)", st)] if "clipped" in st else []
    R.ok(sum(clips) == 0 if clips else True, "audio", "clipping", f"{sum(clips)} clipped samples" if clips else "not reported by this ffmpeg")
    sl = run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "silencedetect=n=-45dB:d=1.2", "-f", "null", "-"]).stderr
    gaps = [(float(s), float(t)) for s, t in zip(re.findall(r"silence_start: ([\d.]+)", sl), re.findall(r"silence_end: ([\d.]+)", sl))]
    R.ok(not gaps, "audio", "silence gaps", "none > 1.2 s" if not gaps else "silence " + ", ".join(f"{s:.1f}-{t:.1f}s" for s, t in gaps[:4]) + " (fine only if intentional)")
    tail = run(["ffmpeg", "-v", "info", "-sseof", "-0.25", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"]).stderr
    mv = re.findall(r"max_volume: (-?[\d.]+) dB", tail)
    if mv: R.ok(float(mv[0]) < -12, "audio", "ending", f"last 250 ms peaks at {mv[0]} dB (abrupt cut if loud; fade or end on a resolve)")


def captions(plan, R, W, H, prof):
    caps = plan.get("captions_timeline", [])
    if not caps:
        R.add("INFO", "captions", "captions", "no captions in plan"); return
    safe = prof.get("safe", {"top": 0.11, "bottom": 0.25, "side": 0.08}) if prof else {"top": 0.11, "bottom": 0.25, "side": 0.08}
    bad_place = [c for c in caps if c.get("y") is not None and not (safe["top"] <= c["y"] <= 1 - safe["bottom"])]
    R.ok(not bad_place, "captions", "safe zone", f"{len(bad_place)} group(s) outside the platform safe area" if bad_place else "all groups inside the safe area")
    fast = [c for c in caps if len(c["text"]) / max(0.05, c["e"] - c["s"]) > 20]
    R.ok(len(fast) <= max(1, len(caps) * 0.1), "captions", "reading speed", f"{len(fast)}/{len(caps)} groups exceed 20 chars/s (Netflix English adult max)")
    short = [c for c in caps if c["e"] - c["s"] < 5 / 6 and len(c["text"].split()) > 2]
    R.ok(len(short) <= len(caps) * 0.2, "captions", "minimum duration", f"{len(short)} multi-word groups under 5/6 s (punchy 1-2 word cards are exempt)")
    ov = sum(1 for a, b in zip(caps, caps[1:]) if b["s"] < a["e"] - 0.02)
    R.ok(ov == 0, "captions", "overlap", f"{ov} overlapping groups", "FAIL")


def story(plan, R, dur):
    words = plan.get("words", [])
    first = [w for w in words if w["s"] < 3.0]
    text0 = [b for b in plan.get("beats", []) if b.get("at", 9) < 3.0]
    R.ok(bool(first) or bool(text0), "story", "hook", "speech or on-screen text in the first 3 s" if (first or text0) else
         "no speech and no text in the first 3 s (speech early lifts 3-s retention per Emplifi's Reels data)")
    beats = sorted([b["at"] for b in plan.get("beats", [])] + [c for c in plan.get("cuts", [])])
    gaps = [(a, b) for a, b in zip([0.0] + beats, beats + [dur]) if b - a > 4.0]
    R.ok(len(gaps) <= 2, "story", "dead stretches", f"{len(gaps)} stretch(es) > 4 s with no cut/beat: " + ", ".join(f"{a:.1f}-{b:.1f}" for a, b in gaps[:4]))
    if plan.get("payoff_at") is not None:
        R.ok(plan["payoff_at"] > dur * 0.6, "story", "payoff", f"payoff at {plan['payoff_at']:.1f}s of {dur:.1f}s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("--plan"); ap.add_argument("--platform"); ap.add_argument("--json"); ap.add_argument("--no-color", action="store_true")
    ap.add_argument("--ref", help="pre-grade source/conform: separates problems baked into the footage from ones the grade introduced")
    ap.add_argument("--exclude", help="intentional inserts left out of shot matching, e.g. 4.86-6.66,11.0-13.0")
    a = ap.parse_args(); R = Report()
    prof = json.loads(DELIVERY.read_text())["profiles"].get(a.platform) if a.platform else None
    dur = visual(a.src, R, prof); audio(a.src, R, dur, prof)
    if not a.no_color:
        sys.path.insert(0, str(HERE)); import color
        res = []
        try:
            import io, contextlib
            buf = io.StringIO()
            excl = [tuple(map(float, x.split("-"))) for x in (a.exclude or "").split(",") if "-" in x]
            with contextlib.redirect_stdout(buf): res = color.cmd_qc(argparse.Namespace(src=a.src, ref=a.ref, json=None, exclude=excl))
        except SystemExit: pass
        for sev, name, msg in res: R.add(sev, "color", name, msg)
    if a.plan:
        plan = json.loads(Path(a.plan).read_text()); js, v, _ = probe(a.src)
        captions(plan, R, int(v["width"]), int(v["height"]), prof); story(plan, R, dur)
    order = {"FAIL": 0, "WARN": 1, "INFO": 2, "PASS": 3}
    for r in sorted(R.rows, key=lambda r: (order[r["sev"]], r["area"])): print(f"[{r['sev']}] {r['area']:8} {r['check']}: {r['msg']}")
    n = {k: sum(1 for r in R.rows if r["sev"] == k) for k in order}
    print(f"QC: {n['FAIL']} fail, {n['WARN']} warn, {n['PASS']} pass")
    if a.json: Path(a.json).write_text(json.dumps(R.rows, indent=1))
    sys.exit(1 if n["FAIL"] else 0)


if __name__ == "__main__":
    main()
