#!/usr/bin/env python3
"""style_dna.py: measure the editing style of reference videos as numbers, and blend styles by percentage.

  python3 style_dna.py extract REF.mp4 --name villa_surin [--words] [--out styles/villa_surin.json]
  python3 style_dna.py blend styles/a.json:60 styles/b.json:40 --out styles/blend.json
  python3 style_dna.py show styles/blend.json            # the profile as editing targets for the plan
  python3 style_dna.py compare styles/target.json FINAL.mp4   # how close an edit came to a target profile

What a profile holds (all measured):
  - pacing: ASL, shot-length distribution, cut-rate curve over the video
  - camera: share of static / pan / push / handheld shots
  - shot sizes: share of ECU..EWS from pose
  - light/colour: luma, contrast, warmth, saturation medians
  - sound: loudness, music likelihood, BPM, speech ratio, words per minute (with --words), onset density
It learns *proportions and rhythms*, never frames, footage, music or graphics, so it cannot copy a video, only describe
how it is cut. Text/caption design is not measured (no OCR installed). Describe that from the reference by eye.
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signals

NUM = ["asl", "asl_p25", "asl_p75", "cuts_per_10s_first", "cuts_per_10s_last", "luma", "contrast", "warmth", "saturation", "lufs",
       "music_prob", "bpm", "speech_ratio", "wpm", "onsets_per_10s", "motion"]
DIST = ["camera", "shot_size"]


def extract(src, name, words=False):
    info = signals.probe(src); dur = info["duration"]
    shots, rows = signals.visual(src, info); au = signals.audio(src, info, words=words)
    L = np.array([s["e"] - s["s"] for s in shots]) if shots else np.array([dur])
    cuts = [s["s"] for s in shots[1:]]
    third = dur / 3
    cam = Counter()
    for s in shots:
        mv = s["cam_move"]
        cam["static" if mv.startswith("static") or "otherwise static" in mv else "pan" if "pan" in mv else "push/pull" if ("push" in mv or "pull" in mv) else "handheld"] += s["e"] - s["s"]
    # shot size from pose on each shot's middle frame
    import footage, tempfile, subprocess
    size = Counter()
    tmp = Path(tempfile.mkdtemp())
    for k, s in enumerate(shots[:60]):
        f = tmp / f"{k}.jpg"
        if footage.grab(src, (s["s"] + s["e"]) / 2, f, 480, info["hdr"]):
            size[footage.people(f)[1]] += s["e"] - s["s"]
    tot = lambda c: {k: round(v / max(1e-6, sum(c.values())), 3) for k, v in c.most_common()}
    wpm = None
    if au["words"]: wpm = round(len(au["words"]) / max(1e-3, sum(b - a for a, b in au["speech"])) * 60, 1)
    p = dict(name=name, source=Path(src).name, duration=round(dur, 2), shots=len(shots),
             asl=round(float(np.mean(L)), 2), asl_p25=round(float(np.percentile(L, 25)), 2), asl_p75=round(float(np.percentile(L, 75)), 2),
             cuts_per_10s_first=round(10 * sum(1 for c in cuts if c < third) / third, 2), cuts_per_10s_last=round(10 * sum(1 for c in cuts if c > 2 * third) / third, 2),
             luma=round(float(np.median([s["luma"] for s in shots])), 3), contrast=round(float(np.median([s["contrast"] for s in shots])), 3),
             warmth=round(float(np.median([s["warmth"] for s in shots])), 3), saturation=round(float(np.median([s["sat"] for s in shots])), 3),
             motion=round(float(np.median([s["motion"] for s in shots])), 2),
             lufs=au["lufs"], music_prob=au["music_prob"], bpm=au["bpm"], speech_ratio=round(sum(b - a for a, b in au["speech"]) / max(dur, 1e-3), 2),
             wpm=wpm, onsets_per_10s=round(10 * len(au["onsets"]) / max(dur, 1e-3), 2), camera=tot(cam), shot_size=tot(size),
             not_measured=["caption/typography design (no OCR)", "graphics style", "music genre"])
    return p


def blend(parts):
    tw = sum(w for _, w in parts)
    out = dict(name="blend:" + "+".join(f"{p['name']}@{w:g}%" for p, w in parts), blend=[(p["name"], w) for p, w in parts])
    for k in NUM:
        vals = [(p.get(k), w) for p, w in parts if p.get(k) is not None]
        if vals: out[k] = round(sum(v * w for v, w in vals) / sum(w for _, w in vals), 3)
    for k in DIST:
        acc = Counter()
        for p, w in parts:
            for kk, v in (p.get(k) or {}).items(): acc[kk] += v * w / tw
        out[k] = {kk: round(v, 3) for kk, v in acc.most_common()}
    return out


def targets(p):
    """Turn a profile into concrete editing targets for the plan."""
    t = [f"average shot length {p['asl']}s (middle half {p.get('asl_p25', '?')}-{p.get('asl_p75', '?')}s)"]
    if p.get("cuts_per_10s_first") is not None:
        acc = p["cuts_per_10s_last"] - p["cuts_per_10s_first"]
        t.append(f"cut rate {p['cuts_per_10s_first']}/10s at the start -> {p['cuts_per_10s_last']}/10s at the end ({'accelerates' if acc > 0.3 else 'decelerates' if acc < -0.3 else 'steady'})")
    if p.get("camera"): t.append("camera time: " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in p["camera"].items()))
    if p.get("shot_size"): t.append("shot sizes: " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in p["shot_size"].items()))
    t.append(f"image: luma {p.get('luma')}, contrast {p.get('contrast')}, warmth {p.get('warmth')}, saturation {p.get('saturation')} "
             f"-> nearest presets: {', '.join(nearest_presets(p))}")
    t.append(f"sound: {p.get('lufs')} LUFS, music likelihood {p.get('music_prob')}, ~{p.get('bpm')} BPM, speech {p.get('speech_ratio')}, "
             f"{p.get('wpm') or '?'} wpm, {p.get('onsets_per_10s')} sound accents/10s")
    return t


def nearest_presets(p):
    P = json.loads((HERE.parent / "presets/color-presets.json").read_text())["presets"]
    def feat(v):
        lk = v["look"]; return np.array([v["correct"].get("mid_y", 0.42), lk.get("contrast", 1.0), lk.get("saturation", 1.0)])
    q = np.array([p.get("luma") or 0.42, (p.get("contrast") or 0.6) / 0.6, (p.get("saturation") or 0.25) / 0.25])
    d = sorted(P, key=lambda k: float(np.sum((feat(P[k]) - q) ** 2 * np.array([4, 1, 1]))))
    return d[:3]


def compare(target, src):
    got = extract(src, "edit")
    rows = []
    for k in ["asl", "cuts_per_10s_first", "cuts_per_10s_last", "luma", "contrast", "saturation", "warmth", "lufs", "speech_ratio", "onsets_per_10s"]:
        if target.get(k) is None or got.get(k) is None: continue
        d = got[k] - target[k]; rel = abs(d) / (abs(target[k]) + 1e-3)
        rows.append((k, target[k], got[k], "close" if rel < 0.2 else "off"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("extract"); e.add_argument("src"); e.add_argument("--name", required=True); e.add_argument("--words", action="store_true"); e.add_argument("--out")
    b = sp.add_parser("blend"); b.add_argument("parts", nargs="+"); b.add_argument("--out", required=True)
    s = sp.add_parser("show"); s.add_argument("profile")
    c = sp.add_parser("compare"); c.add_argument("profile"); c.add_argument("src")
    a = ap.parse_args()
    if a.cmd == "extract":
        p = extract(a.src, a.name, a.words); out = Path(a.out or HERE.parent / "styles" / f"{a.name}.json"); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(p, indent=1)); print(f"style DNA -> {out}"); print("\n".join("  - " + x for x in targets(p)))
    elif a.cmd == "blend":
        parts = []
        for x in a.parts:
            f, w = x.rsplit(":", 1); parts.append((json.loads(Path(f).read_text()), float(w)))
        p = blend(parts); Path(a.out).write_text(json.dumps(p, indent=1)); print(p["name"]); print("\n".join("  - " + x for x in targets(p)))
    elif a.cmd == "show":
        p = json.loads(Path(a.profile).read_text()); print(p.get("name")); print("\n".join("  - " + x for x in targets(p)))
    else:
        for k, t, g, v in compare(json.loads(Path(a.profile).read_text()), a.src): print(f"  {k:20} target {t:>8}  edit {g:>8}  {v}")


if __name__ == "__main__":
    main()
