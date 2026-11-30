"""signals.py: measurable signals of any finished or reference video (shared by retention.py and style_dna.py).

Everything here is MEASURED from pixels and samples. Interpretation (what is "good") lives in the callers and is
labelled as heuristic there.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def probe(src):
    js = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(src)], capture_output=True, text=True).stdout)
    v = next(s for s in js["streams"] if s["codec_type"] == "video"); a = next((s for s in js["streams"] if s["codec_type"] == "audio"), None)
    from medialib import fnum
    return dict(duration=float(js["format"]["duration"]), w=int(v["width"]), h=int(v["height"]), fps=fnum(v.get("avg_frame_rate"), 30),
                hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"), has_audio=a is not None)


def visual(src, info):
    """Shots + per-sample curves via the footage analyzer (no project needed)."""
    import footage
    m = dict(analysis_src=str(src), proxy_path=None, path=str(src), hdr="HDR" if info["hdr"] else "", duration=info["duration"])
    shots, rows = footage.analyze_clip(None, m)
    return shots, rows


def audio(src, info, words=False, model="small"):
    out = dict(rms=[], onsets=[], speech=[], words=[], music_prob=None, bpm=None, lufs=None)
    if not info["has_audio"]: return out
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32); sr = 16000
    if not len(y): return out
    hop = 800; n = len(y) // hop   # 50 ms
    rms = np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12); db = 20 * np.log10(rms)
    out["rms"] = [[round(i * 0.05, 2), round(float(d), 1)] for i, d in enumerate(db)]
    jump = db - np.convolve(db, np.ones(10) / 10, "same")
    out["onsets"] = [round(i * 0.05, 2) for i in range(1, n - 1) if jump[i] > 9 and db[i] > -35 and jump[i] >= jump[i - 1] and jump[i] >= jump[i + 1]]
    try:
        from faster_whisper.vad import get_speech_timestamps, VadOptions
        out["speech"] = [[round(s["start"] / sr, 2), round(s["end"] / sr, 2)] for s in get_speech_timestamps(y, VadOptions(min_silence_duration_ms=300))]
    except Exception: pass
    try:
        import librosa
        y22 = librosa.resample(y[: sr * 300], orig_sr=sr, target_sr=11025)
        oenv = librosa.onset.onset_strength(y=y22, sr=11025); tempo, _ = librosa.beat.beat_track(onset_envelope=oenv, sr=11025)
        ac = librosa.autocorrelate(oenv - oenv.mean(), max_size=len(oenv) // 2)
        per = float(np.max(ac[10:200]) / (ac[0] + 1e-9)) if len(ac) > 200 else 0
        sp = sum(b - a for a, b in out["speech"]) / max(info["duration"], 1e-3)
        out["music_prob"] = round(max(0.0, min(1.0, 1.8 * per - 0.4 * sp)), 2); out["bpm"] = round(float(np.atleast_1d(tempo)[0]), 1)
    except Exception: pass
    e = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-map", "0:a:0", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); out["lufs"] = float(I[-1]) if I else None
    if words and out["speech"]:
        from faster_whisper import WhisperModel
        wm = WhisperModel(model, device="auto", compute_type="int8")
        segs, _ = wm.transcribe(y, word_timestamps=True, vad_filter=True, beam_size=1)
        out["words"] = [dict(s=round(w.start, 2), e=round(w.end, 2), w=w.word.strip()) for s in segs for w in (s.words or [])]
    return out
