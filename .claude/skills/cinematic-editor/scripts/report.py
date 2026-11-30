#!/usr/bin/env python3
"""report.py: post-production report + a pattern library that only learns from REAL results.

  python3 report.py make --final FINAL.mp4 --project P [--plan plans/edit_plan.json] [--brief plans/brief.md] [--timings timings.json] --out REPORT.md
  python3 report.py metrics --video-id aura_offer_v11 --platform reels --views 12000 --avg-watch 9.4 --retention-3s 0.62 \
                            [--completion 0.21] [--shares 40] [--saves 55] [--notes "..."]
  python3 report.py patterns                      # what correlates with results, once there are enough real data points

The report states what was done and measured. It never states or predicts views/retention. The pattern library
(~/.cine/patterns.jsonl) pairs each video's measured edit features with metrics the USER supplies from platform
analytics. Until at least 5 videos have metrics, `patterns` says there isn't enough data instead of inventing trends.
"""
import argparse, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LIB = Path(os.environ.get("CINE_HOME", Path.home() / ".cine")) / "patterns.jsonl"   # outside the skill: survives updates


def make(a):
    import retention, style_dna
    final = Path(a.final)
    m = retention.build(final, json.loads(Path(a.plan).read_text()) if a.plan else None, a.style)
    dna = style_dna.extract(final, final.stem)
    qc_rows = []
    qj = Path(str(final) + ".qc.json")
    if qj.exists(): qc_rows = json.loads(qj.read_text())
    L = [f"# Post-production report: {final.name}", f"_{time.strftime('%Y-%m-%d %H:%M')}_", ""]
    if a.brief and Path(a.brief).exists(): L += ["## Brief", Path(a.brief).read_text().strip(), ""]
    L += ["## What was delivered", f"- {dna['duration']}s, {dna['shots']} detected shots (ASL {dna['asl']}s), loudness {dna['lufs']} LUFS, speech {dna['speech_ratio'] * 100:.0f}%",
          f"- image: luma {dna['luma']}, contrast {dna['contrast']}, saturation {dna['saturation']}, warmth {dna['warmth']}",
          f"- camera: {dna['camera']}; shot sizes: {dna['shot_size']}", ""]
    if a.plan:
        p = json.loads(Path(a.plan).read_text())
        L += ["## Creative decisions (from the plan)"] + [f"- {k}: {v}" for k, v in p.items() if k in ("emotion", "structure", "style", "color_preset", "caption_style", "music", "notes")] + [""]
    L += ["## Retention map (heuristic, not a prediction)"]
    for sev, k, msg in retention.verdicts(m): L.append(f"- [{sev}] {k}: {msg}")
    if qc_rows:
        L += ["", "## QC"] + [f"- [{r['sev']}] {r['area']} {r['check']}: {r['msg']}" for r in qc_rows if r["sev"] != "PASS"] + \
             [f"- {sum(1 for r in qc_rows if r['sev'] == 'PASS')} checks passed"]
    if a.timings and Path(a.timings).exists():
        T = json.loads(Path(a.timings).read_text()); L += ["", "## Time", *[f"- {k}: {v:.0f}s" for k, v in T.items()], f"- total: {sum(T.values()) / 60:.1f} min"]
    L += ["", "## Lessons to carry forward (editor's judgement)", "- (fill in: what worked in review, what the client changed, what to try next)", "",
          "## Performance", "- Unknown until real platform analytics are added: `report.py metrics --video-id "
          f"{final.stem} ...`. No numbers are estimated here."]
    Path(a.out).write_text("\n".join(L) + "\n")
    LIB.parent.mkdir(parents=True, exist_ok=True)
    feats = {k: dna.get(k) for k in style_dna.NUM}; feats.update(camera=dna["camera"], shot_size=dna["shot_size"], dead_zones=len(m["dead_zones"]),
                                                                  hook_speech=m["hook"]["speech"], energy_peak_pos=round(m["energy_peak_s"] / max(1, m["duration"]), 2))
    with open(LIB, "a") as f: f.write(json.dumps(dict(video_id=final.stem, at=time.time(), features=feats, metrics=None)) + "\n")
    print(f"report -> {a.out}; features logged to {LIB} (metrics: none yet)")


def load():
    if not LIB.exists(): return []
    rows = {}
    for line in LIB.read_text().splitlines():
        r = json.loads(line); old = rows.get(r["video_id"], {})
        if r.get("features") is None and old: r["features"] = old.get("features")
        if r.get("metrics") is None and old: r["metrics"] = old.get("metrics")
        rows[r["video_id"]] = r
    return list(rows.values())


def metrics(a):
    m = {k: getattr(a, k) for k in ("platform", "views", "avg_watch", "retention_3s", "completion", "shares", "saves", "notes") if getattr(a, k) is not None}
    m["source"] = "user-supplied platform analytics"; m["recorded_at"] = time.strftime("%Y-%m-%d")
    LIB.parent.mkdir(parents=True, exist_ok=True)
    with open(LIB, "a") as f: f.write(json.dumps(dict(video_id=a.video_id, at=time.time(), features=None, metrics=m)) + "\n")
    print(f"metrics recorded for {a.video_id}")


def patterns(a):
    import numpy as np
    rows = [r for r in load() if r.get("metrics") and r.get("features")]
    if len(rows) < 5:
        print(f"{len(rows)} video(s) have both edit features and real metrics. Need at least 5 before looking for patterns; "
              "with fewer, any 'trend' would be noise. Add metrics with `report.py metrics`."); return
    target = "retention_3s" if all(r["metrics"].get("retention_3s") is not None for r in rows) else "avg_watch"
    y = np.array([r["metrics"].get(target) or 0 for r in rows], float)
    print(f"{len(rows)} videos; correlating edit features with {target} (Spearman; small samples are fragile, treat as hypotheses to A/B test):")
    from scipy.stats import spearmanr
    for k in ["asl", "cuts_per_10s_first", "cuts_per_10s_last", "luma", "saturation", "lufs", "speech_ratio", "onsets_per_10s", "dead_zones", "energy_peak_pos"]:
        x = np.array([r["features"].get(k) if r["features"].get(k) is not None else np.nan for r in rows], float)
        ok = ~np.isnan(x)
        if ok.sum() >= 5 and np.std(x[ok]) > 0:
            rho, pv = spearmanr(x[ok], y[ok]); print(f"  {k:20} rho {rho:+.2f}  p={pv:.2f}  {'(worth an A/B test)' if abs(rho) > 0.5 and pv < 0.1 else ''}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    m = sp.add_parser("make"); m.add_argument("--final", required=True); m.add_argument("--project"); m.add_argument("--plan"); m.add_argument("--brief")
    m.add_argument("--timings"); m.add_argument("--style", default="standard"); m.add_argument("--out", required=True)
    x = sp.add_parser("metrics"); x.add_argument("--video-id", required=True); x.add_argument("--platform")
    for k in ("views", "shares", "saves"): x.add_argument(f"--{k}", type=int)
    for k in ("avg-watch", "retention-3s", "completion"): x.add_argument(f"--{k}", type=float)
    x.add_argument("--notes")
    sp.add_parser("patterns")
    a = ap.parse_args(); {"make": make, "metrics": metrics, "patterns": patterns}[a.cmd](a)


if __name__ == "__main__":
    main()
