#!/usr/bin/env python3
"""Frame-accurate SFX mixer: lines up each sound's *anchor* (its transient or loudest peak) with the
visual event, not the start of the file. That alignment is what makes sound feel glued to motion.

  python3 sfx.py analyze sound.mp3            # show onset / peak / length of a sound
  python3 sfx.py mix cues.json --voice voice.wav --video in.mp4 --out out.mp4

cues.json:
{
  "sounds": {"whoosh": "dl/whoosh.mp3", "pop": "dl/pop.mp3", ...},   # files downloaded for THIS video
  "cues": [
    {"t": 5.35, "sound": "whoosh", "anchor": "peak",  "gain": -8},   # whoosh crests ON the cut
    {"t": 7.10, "sound": "pop",    "anchor": "onset", "gain": -10, "pitch": 2},
    {"t": 9.00, "sound": "riser",  "anchor": "end",   "gain": -14}   # riser finishes ON the hit
  ],
  "music": {"file": "dl/bed.mp3", "gain": -20, "from": 5.35, "duck": 0.55}   # optional
}
t      : output-video seconds of the visual event (the cut, the impact frame, the moment the card lands)
anchor : onset = first transient (clicks, pops, impacts, stamps); peak = loudest moment (whooshes, swells);
         end = last audible moment (risers, reverse cymbals that must END on the hit); start = file start
gain   : dB of the sound's peak RELATIVE to the voice's speech peak level (0 = as loud as the voice peaks)
pitch  : semitones (vary repeats by +-1..3 so they never sound copy-pasted)
speed  : playback rate (2.0 tightens clicks), applied with pitch
hishelf: dB cut above 6 kHz (e.g. -6) to keep air/wind off the voice's sibilance
fade   : seconds of fade-out on the tail (default 0.08)
layer3 : true = add sub (-7 st, <250 Hz) and air (+7 st, >2 kHz) copies (SHAPE "Amplify": full-band whooshes/impacts)
pre    : keep only this many seconds before the anchor (isolate one hit in a variations file)
"""
import argparse, json, subprocess, sys, wave
from pathlib import Path
import numpy as np

SR = 48000


def load(path, speed=1.0, pitch=0.0, hishelf=0.0, extra=""):
    rate = speed * (2 ** (pitch / 12))
    af = []
    if abs(rate - 1) > 1e-3:  # resample = pitch+speed together (tape-style), the way editors do it in the NLE
        af.append(f"asetrate={int(SR * rate)},aresample={SR}")
    if hishelf:
        af.append(f"highshelf=f=6000:g={hishelf}")
    if extra:
        af.append(extra)
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR)] + (["-af", ",".join(af)] if af else []) + ["-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


VOCAL_CHAIN = ("highpass=f=80,"                                            # rumble out first so the denoiser profiles the room, not the HVAC
               "afftdn=nr=20:nf=-45:tn=1,"                                  # denoise with noise tracking (room tone between words)
               "agate=threshold=0.025:ratio=4:attack=2:release=120:range=0.1,"   # downward expander: tames room echo between words
               "lowpass=f=14000,"
               "equalizer=f=110:t=q:w=1.0:g=3,"                            # warmth (Gavin Herman +4.6 dB @100-110 Hz, toned down)
               "equalizer=f=3000:t=q:w=1.4:g=1,"                           # light presence for phone speakers
               "acompressor=threshold=0.1:ratio=1.6:attack=3:release=80:makeup=1.3,"  # gentle 1.6:1 (2:1 lifts room echo in reverberant spaces)
               "deesser=i=0.6:m=0.6:f=0.5,"                                # firmer de-ess
               "alimiter=limit=0.708:attack=7:release=100")                # ceiling -3 dB


def vocal_chain(path, out):
    """Gavin Herman's 5-plugin vocal pass, translated to ffmpeg filters."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-af", VOCAL_CHAIN, "-ac", "1", "-ar", str(SR), str(out)], check=True)
    return out


def envelope(x, win=0.005):
    k = max(1, int(win * SR)); return np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))


def anchors(x):
    env = envelope(x); pk = float(env.max()) + 1e-9
    db = 20 * np.log10(env / pk + 1e-9)
    above = np.where(db > -24)[0]
    onset = int(above[0]) if len(above) else 0
    # sharpen onset to the steepest rise just before the threshold crossing
    lo = max(0, onset - int(0.02 * SR)); d = np.diff(env[lo:onset + 1]) if onset > lo else np.array([0])
    onset = lo + int(np.argmax(d)) if len(d) > 1 else onset
    end_i = int(above[-1]) if len(above) else len(x) - 1
    return dict(onset=onset, peak=int(np.argmax(env)), end=end_i, start=0, peak_amp=float(np.abs(x).max()))


def speech_peak(voice):
    """Robust 'voice peak' reference: 99th percentile of the 50 ms envelope over speech."""
    env = envelope(voice, 0.05); act = env[env > env.max() * 0.05]
    return float(np.percentile(act, 99)) if len(act) else float(env.max())


def mix(cfg, voice, dur):
    out = np.zeros(int(dur * SR) + SR, np.float32)
    out[:len(voice)] += voice[:len(out)]
    ref = speech_peak(voice) * 1.8  # envelope->sample-peak factor for speech
    base = Path(cfg.get("_base", "."))
    cache = {}
    log = []
    for c in cfg["cues"]:
        key = (c["sound"], c.get("speed", 1.0), c.get("pitch", 0.0), c.get("hishelf", 0.0), c.get("_filter", ""))
        if key not in cache:
            p = Path(cfg["sounds"][c["sound"]]); p = p if p.is_absolute() else base / p
            x = load(p, *key[1:]); cache[key] = (x, anchors(x))
        x, an = cache[key]
        x = x.copy()
        if c.get("trim"): x = x[:int(c["trim"] * SR)]
        f = int(c.get("fade", 0.08) * SR)
        if 0 < f < len(x): x[-f:] *= np.linspace(1, 0, f)
        if c.get("layer3"):  # SHAPE 'Amplify': add a sub copy (-7 st, <250 Hz) and an air copy (+7 st, >2 kHz)
            for dp, filt, dg in ((-7, "lowpass=f=250", -4), (7, "highpass=f=2000", -8)):
                sub = dict(c); sub.pop("layer3"); sub["pitch"] = c.get("pitch", 0) + dp; sub["gain"] = c.get("gain", -10) + dg
                sub["_filter"] = filt; cfg["cues"].append(sub)
        g = ref * 10 ** (c.get("gain", -10) / 20) / (an["peak_amp"] + 1e-9)
        a = an[c.get("anchor", "onset")]
        if c.get("pre") is not None:  # keep only `pre` s before the anchor (isolates one hit in a multi-take file)
            cut = max(0, a - int(c["pre"] * SR)); x = x[cut:]; a -= cut
            r = min(len(x), int(0.004 * SR)); x[:r] *= np.linspace(0, 1, r)
        i0 = int(round(c["t"] * SR)) - a
        s0 = max(0, -i0); i0 = max(0, i0)
        seg = x[s0:s0 + len(out) - i0] * g
        out[i0:i0 + len(seg)] += seg
        log.append(f"{c['t']:7.2f}s {c['sound']:<14} anchor={c.get('anchor','onset'):<5} lead={a / SR * 1000:5.0f}ms gain={c.get('gain',-10)}dB")
    m = cfg.get("music")
    if m:
        p = Path(m["file"]); p = p if p.is_absolute() else base / p
        mu = load(p); i0 = int(m.get("from", 0) * SR); n = len(out) - i0
        mu = np.tile(mu, n // len(mu) + 1)[:n] * 10 ** (m.get("gain", -20) / 20)
        env = np.convolve(np.abs(voice), np.ones(int(0.15 * SR)) / (0.15 * SR), "same")
        env = np.pad(env, (0, max(0, len(out) - len(env))))[i0:i0 + n]
        mu *= 1 - m.get("duck", 0.55) * np.clip(env / (ref / 6), 0, 1)
        fi = int(0.03 * SR); mu[:fi] *= np.linspace(0, 1, fi)
        out[i0:] += mu
    pk = np.abs(out).max()
    if pk > 0.97: out *= 0.97 / pk   # simple peak safety; loudness is set by the voice
    return out[:int(dur * SR)], log


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("analyze"); a.add_argument("files", nargs="+")
    m = sp.add_parser("mix"); m.add_argument("cues"); m.add_argument("--voice", required=True)
    m.add_argument("--video", required=True); m.add_argument("--out", required=True)
    m.add_argument("--vocal-chain", action="store_true", help="run the 5-step vocal pass (denoise, gate, EQ, 2:1 comp, de-ess, limit) first")
    m.add_argument("--master", type=float, default=-14.0, help="integrated LUFS target; -14 with -1.5 dBTP is the safest common social target")
    args = ap.parse_args()
    if args.cmd == "analyze":
        for f in args.files:
            x = load(f); an = anchors(x)
            print(f"{Path(f).name}: len {len(x)/SR:.2f}s onset {an['onset']/SR*1000:.0f}ms peak {an['peak']/SR*1000:.0f}ms end {an['end']/SR*1000:.0f}ms")
        return
    cfg = json.load(open(args.cues)); cfg["_base"] = str(Path(args.cues).parent)
    if args.vocal_chain:
        args.voice = str(vocal_chain(args.voice, Path(args.out).with_suffix(".voice.wav")))
        print("vocal chain applied")
    voice = load(args.voice)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", args.video],
                               capture_output=True, text=True).stdout)
    out, log = mix(cfg, voice, dur)
    print("\n".join(log))
    tmp = Path(args.out).with_suffix(".mix.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
    if args.master is not None:  # two-pass loudness master for social delivery (-16..-14 LUFS, true peak <= -1 dBTP)
        meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af",
                               f"loudnorm=I={args.master}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        js = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
        af = (f"loudnorm=I={args.master}:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
              f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
        mastered = tmp.with_suffix(".master.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-af", af, "-ar", str(SR), str(mastered)], check=True)
        tmp = mastered
        print(f"mastered: input {js['input_i']} LUFS / {js['input_tp']} dBTP -> target {args.master} LUFS, TP -1.5")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", args.video, "-i", str(tmp), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", args.out], check=True)
    print("->", args.out)


if __name__ == "__main__":
    main()
