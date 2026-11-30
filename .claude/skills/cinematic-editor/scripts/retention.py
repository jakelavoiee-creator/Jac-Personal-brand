#!/usr/bin/env python3
"""retention.py: retention MAP of an edit: where attention is likely held or lost, second by second.

  python3 retention.py FINAL.mp4 [--plan edit_plan.json] [--style fast|standard|luxury|emotional] [--png map.png] [--json map.json]

It measures stimulus changes (cuts, camera/subject motion spikes, loudness onsets, speech starts, silences, text
events from the plan) and compares their spacing with the style's target rhythm. It reports:
  - hook check (first 3 s: speech? motion? a change? text?)
  - dead zones (longer than the style allows with no change)
  - overload zones (more changes per second than a viewer can parse)
  - energy curve (motion + loudness) and where the peak sits (payoff should be in the last ~40%)
This is a HEURISTIC map built from editing principles (pattern interrupts, orienting response, habituation). It is
not a prediction of real platform retention, which only the platform's analytics can show.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signals

STYLE = {   # max seconds without any change, max changes per second (sustained 2 s)
    "fast": dict(max_gap=2.5, max_rate=3.0), "standard": dict(max_gap=4.0, max_rate=2.5),
    "luxury": dict(max_gap=6.0, max_rate=1.5), "emotional": dict(max_gap=8.0, max_rate=1.2)}


def build(src, plan=None, style="standard"):
    info = signals.probe(src); dur = info["duration"]
    shots, rows = signals.visual(src, info); au = signals.audio(src, info)
    ev = []   # (t, kind, weight)
    ev += [(s["s"], "cut", 1.0) for s in shots[1:]]
    if rows:
        fps = 1 / max(1e-3, rows[1]["t"] - rows[0]["t"]) if len(rows) > 1 else 10
        mot = np.array([r["resid"] + abs(r["tx"]) + abs(r["ty"]) + abs(r["sc"] - 1) for r in rows]) * fps
        base = np.convolve(mot, np.ones(int(fps * 2)) / int(fps * 2), "same")
        for k in range(1, len(mot) - 1):
            if mot[k] > max(0.08, base[k] * 2.2) and mot[k] >= mot[k - 1] and mot[k] >= mot[k + 1]: ev.append((rows[k]["t"], "motion", 0.6))
    ev += [(t, "sound", 0.5) for t in au["onsets"]]
    ev += [(a, "speech_start", 0.6) for a, b in au["speech"]]
    for (a, b), (c, d) in zip(au["speech"], au["speech"][1:]):
        if 0.6 <= c - b <= 2.0: ev.append((b, "pause", 0.4))      # a deliberate silence is also a change
    if plan:
        for c in plan.get("captions_timeline", []): ev.append((c["s"], "text", 0.5))
        for b in plan.get("beats", []): ev.append((b.get("at", 0), "graphic", 0.8))
    ev = sorted((round(t, 2), k, w) for t, k, w in ev if 0 <= t <= dur)
    S = STYLE[style]
    times = [0.0] + [t for t, _, _ in ev] + [dur]
    dead = [(round(a, 2), round(b, 2)) for a, b in zip(times, times[1:]) if b - a > S["max_gap"]]
    sec = np.zeros(int(np.ceil(dur)) + 1)
    for t, k, w in ev: sec[int(t)] += 1
    rate2 = np.convolve(sec, np.ones(2) / 2, "same")
    over = [int(i) for i in np.where(rate2 > S["max_rate"])[0]]
    # energy: motion + loudness, 1 s bins
    en = np.zeros(len(sec))
    if rows:
        for r in rows: en[int(r["t"])] += r["resid"] * 100 + abs(r["tx"]) * 50
        en = en / (en.max() + 1e-9)
    if au["rms"]:
        lv = np.zeros(len(sec)); cnt = np.zeros(len(sec))
        for t, d in au["rms"]:
            i = int(t)
            if i < len(lv): lv[i] += d; cnt[i] += 1
        lv = np.where(cnt > 0, lv / np.maximum(cnt, 1), -60); lv = (np.clip(lv, -40, -10) + 40) / 30
        en = 0.5 * en + 0.5 * lv
    peak = int(np.argmax(np.convolve(en, np.ones(3) / 3, "same"))) if len(en) else 0
    first3 = [e for e in ev if e[0] < 3.0]
    hook = dict(speech=any(a < 3.0 for a, b in au["speech"]), changes=len(first3), text=any(k == "text" and t < 3 for t, k, _ in ev),
                first_change=round(ev[0][0], 2) if ev else None)
    risk = np.zeros(len(sec))      # heuristic attention-risk curve (0 good .. 1 high risk)
    last = 0.0
    for i in range(len(sec)):
        hits = [t for t, _, _ in ev if t <= i + 1]
        last = hits[-1] if hits else 0.0
        gap = (i + 1) - last
        risk[i] = min(1.0, max(0.0, gap / S["max_gap"] - 0.3)) * 0.8 + (0.2 if i in over else 0)
    return dict(source=str(src), style=style, duration=round(dur, 2), events=ev, dead_zones=dead, overload_seconds=over, hook=hook,
                energy=[round(float(x), 3) for x in en], energy_peak_s=peak, risk=[round(float(x), 2) for x in risk],
                shots=len(shots), asl=round(dur / max(1, len(shots)), 2), speech_ratio=round(sum(b - a for a, b in au["speech"]) / max(dur, 1e-3), 2),
                lufs=au["lufs"])


def verdicts(m):
    v = []
    h = m["hook"]
    v.append(("PASS" if (h["speech"] or h["text"]) and h["changes"] >= 1 else "WARN", "hook",
              f"first 3 s: speech={h['speech']} text={h['text']} changes={h['changes']} (first at {h['first_change']}s)"))
    v.append(("PASS" if not m["dead_zones"] else "WARN", "dead zones", "none" if not m["dead_zones"] else
              ", ".join(f"{a:.1f}-{b:.1f}s" for a, b in m["dead_zones"][:6]) + f" exceed the {m['style']} gap limit"))
    v.append(("PASS" if len(m["overload_seconds"]) <= max(1, m["duration"] * 0.08) else "WARN", "overload",
              f"{len(m['overload_seconds'])} second(s) above the {m['style']} change rate" + (f": {m['overload_seconds'][:8]}" if m["overload_seconds"] else "")))
    pos = m["energy_peak_s"] / max(1, m["duration"])
    v.append(("PASS" if pos > 0.55 else "WARN", "energy peak", f"peak at {m['energy_peak_s']}s ({pos * 100:.0f}% through). Payoff usually belongs in the last 40%"))
    return v


def png(m, out):
    import cv2
    W, H = 1400, 360; img = np.full((H, W, 3), 22, np.uint8); d = max(1e-3, m["duration"]); X = lambda t: int(40 + (W - 60) * t / d)
    for a, b in m["dead_zones"]: cv2.rectangle(img, (X(a), 30), (X(b), H - 40), (40, 40, 110), -1)
    col = dict(cut=(255, 255, 255), motion=(120, 200, 255), sound=(120, 255, 160), speech_start=(255, 210, 120), pause=(200, 160, 255), text=(255, 120, 200), graphic=(0, 200, 255))
    for t, k, w in m["events"]: cv2.line(img, (X(t), H - 40), (X(t), H - 40 - int(60 * w)), col.get(k, (200, 200, 200)), 2)
    pts = [(X(i + 0.5), int(H - 120 - 160 * e)) for i, e in enumerate(m["energy"])]
    for p, q in zip(pts, pts[1:]): cv2.line(img, p, q, (0, 220, 255), 2)
    rk = [(X(i + 0.5), int(H - 120 - 160 * r)) for i, r in enumerate(m["risk"])]
    for p, q in zip(rk, rk[1:]): cv2.line(img, p, q, (60, 60, 255), 1)
    for s in range(0, int(d) + 1, max(1, int(d // 15))): cv2.putText(img, f"{s}s", (X(s) - 8, H - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
    cv2.putText(img, f"retention map ({m['style']}): yellow=energy  red=attention risk  dark-red boxes=dead zones  ticks=events", (40, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1)
    cv2.imwrite(str(out), img)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("--plan"); ap.add_argument("--style", default="standard", choices=list(STYLE))
    ap.add_argument("--png"); ap.add_argument("--json")
    a = ap.parse_args()
    m = build(a.src, json.loads(Path(a.plan).read_text()) if a.plan else None, a.style)
    print(f"{Path(a.src).name}: {m['duration']}s, {m['shots']} shots (ASL {m['asl']}s), {len(m['events'])} change events, speech {m['speech_ratio'] * 100:.0f}%")
    for sev, k, msg in verdicts(m): print(f"[{sev}] {k}: {msg}")
    if a.png: png(m, a.png); print("map:", a.png)
    if a.json: Path(a.json).write_text(json.dumps(m))


if __name__ == "__main__":
    main()
