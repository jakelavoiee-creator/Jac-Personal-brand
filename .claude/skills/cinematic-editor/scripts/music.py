#!/usr/bin/env python3
"""music.py: music intelligence. Analyze a track's tempo, beats, downbeats, bars, phrases, energy, builds, drops and
breakdowns; then propose cut points with a chosen strategy, and fit a track to an edit.

  python3 music.py analyze TRACK.mp3 [--json map.json]
  python3 music.py cuts TRACK.mp3 --strategy montage|emotional|luxury|trailer|dialogue --duration 30 [--start auto|12.0]
  python3 music.py fit TRACK.mp3 --duration 34.2 --out bed.wav [--payoff 30.9]   # choose the best window, end on a bar

Notes: beat tracking is reliable on clear-groove music and weak on rubato/ambient tracks (the confidence value says so).
Downbeats are estimated (beat-strength phase over 4/4 bars), not guaranteed.
"""
import argparse, json, sys, subprocess
from pathlib import Path
import numpy as np


def load(path, sr=22050):
    import librosa
    y, sr = librosa.load(str(path), sr=sr, mono=True)
    return y, sr


def analyze(path):
    import librosa
    y, sr = load(path); hop = 512
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop, units="frames")
    tempo = float(np.atleast_1d(tempo)[0]); bt = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    # beat confidence: how periodic the onset envelope is at the tracked tempo
    conf = float(np.clip(np.median(onset[beats]) / (np.median(onset) + 1e-6) / 3, 0, 1)) if len(beats) else 0.0
    # downbeat phase: which beat (mod 4) carries the strongest low-frequency onsets
    S = np.abs(librosa.stft(y, hop_length=hop)); f = librosa.fft_frequencies(sr=sr)
    low = S[f < 150].mean(0); lowb = low[np.clip(beats, 0, len(low) - 1)] if len(beats) else np.array([])
    phase = int(np.argmax([lowb[k::4].mean() if len(lowb[k::4]) else 0 for k in range(4)])) if len(lowb) >= 8 else 0
    downbeats = bt[phase::4]; bars = downbeats
    phrases = bars[::4]   # 4-bar phrases (common pop/EDM structure)
    # energy curve (RMS, 0.5 s), builds (sustained rise), drops (sharp rise after a dip), breakdowns (sustained low)
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]; t = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
    k = max(1, int(0.5 * sr / hop)); e = np.convolve(rms, np.ones(k) / k, "same"); e = e / (e.max() + 1e-9)
    de = np.gradient(np.convolve(e, np.ones(k * 4) / (k * 4), "same"))
    drops = [float(t[i]) for i in range(k * 4, len(e) - k) if e[i] - e[i - k * 2] > 0.35 and e[i] > 0.6 and (not 0)]
    drops = sorted({round(x, 1) for x in drops})
    dd = []
    for x in drops:
        if not dd or x - dd[-1] > 4: dd.append(x)
    builds = [float(t[i]) for i in range(len(de)) if de[i] > np.percentile(de, 97)]
    bb = []
    for x in builds:
        if not bb or x - bb[-1] > 6: bb.append(round(x, 1))
    lowmask = e < 0.35; breakdowns = []
    i = 0
    while i < len(lowmask):
        if lowmask[i]:
            j = i
            while j < len(lowmask) and lowmask[j]: j += 1
            if t[min(j, len(t) - 1)] - t[i] > 3: breakdowns.append([round(float(t[i]), 1), round(float(t[min(j, len(t) - 1)]), 1)])
            i = j
        else: i += 1
    # sections by structural novelty (chroma + mfcc agglomerative segmentation)
    try:
        feat = np.vstack([librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop), librosa.feature.mfcc(y=y, sr=sr, hop_length=hop, n_mfcc=13)])
        nseg = max(3, min(8, int(len(y) / sr / 15)))
        bnd = librosa.segment.agglomerative(feat, nseg); sections = librosa.frames_to_time(bnd, sr=sr, hop_length=hop).round(2).tolist()
    except Exception: sections = []
    return dict(file=str(path), duration=round(len(y) / sr, 2), bpm=round(tempo, 1), beat_confidence=round(conf, 2),
                beats=bt.round(3).tolist(), downbeats=downbeats.round(3).tolist(), bars=len(bars), phrases=phrases.round(3).tolist(),
                drops=dd, builds=bb, breakdowns=breakdowns, sections=sections,
                energy=[[round(float(a), 2), round(float(b), 3)] for a, b in zip(t[::k], e[::k])])


STRATEGY = {
    # how to relate cuts to the grid. offset in frames relative to the beat (+ = after)
    "montage":   dict(grid="beat", every=1, offset=0, note="cut ON the beat; change layout on the bar; double-time into drops"),
    "trailer":   dict(grid="beat", every=2, offset=0, note="cut on strong beats; hits on downbeats; silence before the drop"),
    "luxury":    dict(grid="bar", every=1, offset=2, note="cut 1-2 frames AFTER the downbeat (feels unhurried); hold through phrases"),
    "emotional": dict(grid="phrase", every=1, offset=-3, note="cut on phrases, slightly BEFORE the downbeat so the picture leads the feeling"),
    "dialogue":  dict(grid="bar", every=2, offset=0, note="speech is the clock; music only decides section changes and swells"),
}


def cuts(m, strategy, duration, start):
    s = STRATEGY[strategy]; fps = 30
    grid = {"beat": m["beats"], "bar": m["downbeats"], "phrase": m["phrases"] or m["downbeats"][::4]}[s["grid"]]
    pts = [x - start + s["offset"] / fps for x in grid[::s["every"]] if start <= x - 1e-6 and x - start <= duration]
    return dict(strategy=strategy, note=s["note"], cuts=[round(p, 3) for p in pts if p > 0.25])


def best_window(m, duration, payoff=None):
    """Pick the start time so the edit covers the track's strongest section and (optionally) a drop lands on the payoff."""
    db = m["downbeats"] or m["beats"]
    best, score_best = 0.0, -1
    en = np.array(m["energy"]) if m["energy"] else np.zeros((1, 2))
    for st in db:
        if st + duration > m["duration"]: break
        seg = en[(en[:, 0] >= st) & (en[:, 0] <= st + duration)]
        score = seg[:, 1].mean() if len(seg) else 0
        if payoff is not None and m["drops"]:
            near = min(abs((d - st) - payoff) for d in m["drops"]); score += 0.5 * np.exp(-near / 0.3)
        if st < 1.0: score -= 0.05   # prefer entering at a strong bar, not the quiet intro
        if score > score_best: best, score_best = st, score
    return float(best)


def fit(path, duration, out, payoff=None):
    m = analyze(path); st = best_window(m, duration, payoff)
    bars_after = [b for b in m["downbeats"] if b > st + duration - 0.5]
    end = (bars_after[0] if bars_after else st + duration) - st
    end = min(end, duration + 1.5)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{st:.3f}", "-t", f"{end:.3f}", "-i", str(path), "-af",
                    f"afade=t=in:d=0.03,afade=t=out:st={max(0, end - 0.8):.3f}:d=0.8", "-ar", "48000", "-ac", "2", str(out)], check=True)
    return dict(start=round(st, 3), length=round(end, 3), bpm=m["bpm"], drop_in_edit=[round(d - st, 2) for d in m["drops"] if st <= d <= st + end])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a1 = sp.add_parser("analyze"); a1.add_argument("track"); a1.add_argument("--json")
    a2 = sp.add_parser("cuts"); a2.add_argument("track"); a2.add_argument("--strategy", choices=list(STRATEGY), default="montage")
    a2.add_argument("--duration", type=float, required=True); a2.add_argument("--start", default="auto")
    a3 = sp.add_parser("fit"); a3.add_argument("track"); a3.add_argument("--duration", type=float, required=True); a3.add_argument("--out", required=True)
    a3.add_argument("--payoff", type=float)
    a = ap.parse_args()
    if a.cmd == "analyze":
        m = analyze(a.track)
        if a.json: Path(a.json).write_text(json.dumps(m))
        print(f"{Path(a.track).name}: {m['duration']}s, {m['bpm']} BPM (confidence {m['beat_confidence']}), {m['bars']} bars, "
              f"drops {m['drops']}, builds {m['builds']}, breakdowns {m['breakdowns']}, sections {m['sections']}")
    elif a.cmd == "cuts":
        m = analyze(a.track); st = best_window(m, a.duration) if a.start == "auto" else float(a.start)
        r = cuts(m, a.strategy, a.duration, st); print(json.dumps(dict(start=st, **r), indent=1))
    else:
        print(json.dumps(fit(a.track, a.duration, a.out, a.payoff), indent=1))


if __name__ == "__main__":
    main()
