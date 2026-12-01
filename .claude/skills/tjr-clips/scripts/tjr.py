#!/usr/bin/env python3
"""tjr.py - TJR clipping pipeline (Content Rewards / Reach campaign).

  pull   list TJR's latest uploads + streams from his YouTube channels -> sources.json
  scan   read captions only (no video download), rank 15-60s moments   -> moments.md / moments.json
  cut    batch-cut picks.json: 9:16, word-highlight captions, hook title, cover frame -> clips + manifest
  check  re-validate a picks.json against the campaign rules without cutting

The look (locked):
  hook title  Anton, white on a black box, top of frame, whole clip, one *highlighted* word in money green
  captions    Montserrat Black, ALL CAPS, 1-3 words, white + heavy black outline, active word green + pop
  framing     'face' = face-tracked 9:16 crop | 'fit' = full 16:9 frame over its own blurred fill (charts/streams)

Builds on the youtube-watch and aura-miami-clips skills in this repo (download, face tracking, captions).
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(SKILLS / "youtube-watch" / "scripts"))
sys.path.insert(0, str(SKILLS / "aura-miami-clips" / "scripts"))
import yt  # noqa: E402
import clips  # noqa: E402

FONTS = HERE.parent / "fonts"
OUT = Path(os.environ.get("TJR_CLIPS_DIR", "tjr-clips"))
clips.OUT = OUT  # caption cache lives under tjr-clips/sources/

CHANNELS = [
    "https://www.youtube.com/@TJRTrades/videos",
    "https://www.youtube.com/@TJRTrades/streams",
    "https://www.youtube.com/@TRichesTrades/videos",
    "https://www.youtube.com/@TRichesTrades/streams",
]

# Design tokens
W, H = 1080, 1920
GREEN = "#00E676"      # money green: active caption word + hook highlight
WHITE, BLACK = "#FFFFFF", "#000000"
CAP_SIZE, HOOK_SIZE = 84, 92
CAP_Y = 560            # caption baseline distance from bottom (clears TikTok/Shorts UI, sits under the face)
HOOK_Y = 250           # hook distance from top (clears the platform top bar)


def ass_color(hex_rgb, alpha=0):
    r, g, b = hex_rgb[1:3], hex_rgb[3:5], hex_rgb[5:7]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


# ------------------------------------------------------------------ source quality (locked: 1080p or 4K only)

FMT = "bv*[height>=1080][height<=2160]+ba/b[height>=1080][height<=2160]"


def cut_segment_hq(src, start, end, work, name):
    """Like clips.cut_segment, but only 1080p-4K sources. Lower quality = hard stop, never a silent fallback."""
    dur = end - start
    raw = work / f".{name}.src.mp4"
    if yt.is_url(src):
        r = subprocess.run(yt.ytdlp() + ["-f", FMT, "-S", "res:2160,fps,vcodec:avc", "--merge-output-format", "mp4",
                                         "--download-sections", f"*{start:.2f}-{end:.2f}",
                                         "--force-keyframes-at-cuts", "-o", str(raw), "--force-overwrites", src],
                           capture_output=True, text=True)
        if r.returncode or not raw.exists():
            last = (r.stderr.strip().splitlines() or ["?"])[-1]
            raise RuntimeError(f"no 1080p/4K stream for {src} ({last}). Sign-in cookies (YT_COOKIES) unlock HD.")
        src_video, ss = raw, 0.0
    else:
        src_video, ss = Path(src), start
    hgt = int(yt.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                      "-of", "csv=p=0", str(src_video)]).stdout.strip().split(",")[0])
    wid = int(yt.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width",
                      "-of", "csv=p=0", str(src_video)]).stdout.strip().split(",")[0])
    if min(hgt, wid) < 1080:
        raw.unlink(missing_ok=True)
        raise RuntimeError(f"{src} is {wid}x{hgt} - below 1080p, rejected")
    clip = work / f".{name}.cut.mp4"
    yt.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", str(src_video), "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "aac", "-b:a", "256k", str(clip)])
    raw.unlink(missing_ok=True)
    print(f"[source] {wid}x{hgt}", file=sys.stderr)
    return clip


clips.cut_segment = cut_segment_hq  # every download in this pipeline goes through the HD gate


# ------------------------------------------------------------------ pull

def cmd_pull(a):
    rows, seen = [], set()
    for ch in a.channels or CHANNELS:
        r = subprocess.run(yt.ytdlp() + ["--flat-playlist", "-I", f"1:{a.n}", "-J", ch],
                           capture_output=True, text=True)
        if r.returncode:
            print(f"[pull] {ch}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'failed'}",
                  file=sys.stderr)
            continue
        for e in json.loads(r.stdout).get("entries") or []:
            vid, d = e.get("id"), e.get("duration") or 0
            if not vid or vid in seen or (d and d < a.min_minutes * 60):
                continue
            seen.add(vid)
            rows.append({"id": vid, "title": e.get("title"), "duration": d, "channel": ch.split("/")[3],
                         "kind": ch.rsplit("/", 1)[-1], "url": f"https://www.youtube.com/watch?v={vid}",
                         "views": e.get("view_count")})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sources.json").write_text(json.dumps(rows, indent=1))
    for i, r in enumerate(rows, 1):
        print(f"{i:>2}. [{r['kind']:<7}] {yt.ts(r['duration']) if r['duration'] else '?':>8}  {r['title']}\n"
              f"    {r['url']}")
    print(f"\n{len(rows)} sources -> {OUT / 'sources.json'}", file=sys.stderr)


# ------------------------------------------------------------------ scan

HOOKS = ["listen", "here's the thing", "the truth is", "nobody", "let me tell you", "honestly", "real talk",
         "the reason", "this is why", "if you", "stop", "never", "the problem", "most traders", "most people",
         "99", "bro", "dude", "you guys", "watch this", "oh my god", "no way", "the secret", "the biggest",
         "i lost", "i made", "i blew", "when i started", "the moment", "you need to", "don't ever"]
STAKES = ["thousand", "million", "grand", "profit", "loss", "lost", "blew", "account", "funded", "payout",
          "rich", "broke", "money", "prop firm", "100k", "50k", "10k", "dollars", "bank", "paid", "quit my job"]
TRADING = ["trade", "trading", "trader", "chart", "entry", "stop loss", "liquidity", "market", "nasdaq",
           "bias", "setup", "risk", "discipline", "patience", "psychology", "emotion", "revenge", "fomo",
           "consistency", "strategy", "edge", "journal", "backtest", "red day", "green day"]
ENERGY = ["laugh", "haha", "crazy", "insane", "literally", "oh my god", "what the", "holy", "no way",
          "let's go", "lets go", "boom", "unbelievable", "hilarious", "dumb", "stupid", "wild", "chat"]
ADS = ["sponsor", "use code", "discount", "link in", "link below", "subscribe", "like the video", "giveaway",
       "promo", "affiliate", "sign up", "my discord", "join the"]
NOISE = ["[music]", "[applause]", "um", "uh"]
WEAK_START = ("and ", "but ", "so ", "because ", "or ", "which ", "that ")


def count(t, terms):
    return sum(len(re.findall(r"(?<!\w)" + re.escape(x) + r"(?!\w)", t)) for x in terms)


def score(text):
    t = text.lower()
    words = t.split()
    n = max(len(words), 1)
    head = " ".join(words[:12])
    p = {
        "hook": 4.0 * (count(head, HOOKS) > 0) + 0.6 * count(t, HOOKS),
        "stakes": 1.2 * count(t, STAKES) + 1.5 * len(re.findall(r"\$\d|\d+k\b|\d+ ?percent|\d{2,}", t)),
        "trading": 0.6 * min(count(t, TRADING), 6),
        "energy": 1.5 * count(t, ENERGY) + 1.0 * t.count("!"),
        "you": 10.0 * count(t, ["you", "your", "you're"]) / n,
        "pace": 1.5 if 2.2 <= n / 30 <= 3.6 else 0,  # rough words/sec band of a punchy speaker
        "weak_start": -2.5 * head.startswith(WEAK_START),
        "noise": -1.0 * count(t, NOISE),
        "ads": -12.0 * (count(t, ADS) > 0),
    }
    return sum(p.values()), {k: round(v, 1) for k, v in p.items() if v}


def cmd_scan(a):
    srcs = a.src
    if not srcs:
        f = OUT / "sources.json"
        if not f.exists():
            yt.die("nothing to scan: pass URLs or run `tjr.py pull` first")
        srcs = [r["url"] for r in json.loads(f.read_text())][: a.limit]
    found = []
    for url in srcs:
        segs, title = clips.load_segments(url)
        if not segs:
            print(f"[scan] no captions: {title} ({url}) - use `yt.py ask` or watch it", file=sys.stderr)
            continue
        cands = []
        for i, (s0, _, _) in enumerate(segs):
            text, end = [], s0
            for s, e, t in segs[i:]:
                if e - s0 > a.max:
                    break
                text.append(t)
                end = e
                if e - s0 >= a.target:
                    break
            if end - s0 < a.min:
                continue
            sc, why = score(" ".join(text))
            cands.append({"score": round(sc, 1), "start": s0, "end": end, "text": " ".join(text), "why": why})
        picked = []
        for c in sorted(cands, key=lambda c: -c["score"]):
            if all(c["end"] <= p["start"] or c["start"] >= p["end"] for p in picked):
                picked.append(c)
            if len(picked) >= a.per_video:
                break
        for c in picked:
            c.update(src=url, title=title)
        found += picked
        print(f"[scan] {len(picked)} moments: {title}", file=sys.stderr)
    found.sort(key=lambda c: -c["score"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "moments.json").write_text(json.dumps(found, indent=1))
    md = ["# TJR moments (caption pre-filter)", "",
          "Scores only rank. **Verify each one**: does it stand alone, hook in 2s, show TJR, and stay positive?", ""]
    for i, c in enumerate(found, 1):
        vid = clips.video_id(c["src"])
        md += [f"## {i}. score {c['score']} - {c['title']}",
               f"`{yt.ts(c['start'])} -> {yt.ts(c['end'])}` ({c['end'] - c['start']:.0f}s) - "
               f"https://youtu.be/{vid}?t={int(c['start'])} - {c['why']}", "", f"> {c['text']}", ""]
    (OUT / "moments.md").write_text("\n".join(md))
    print(OUT / "moments.md")


# ------------------------------------------------------------------ rules

BANNED_WORDS = ["scam", "fraud", "fake guru", "exposed", "liar", "con man", "ponzi"]  # negative-portrayal bait


def validate(p, i):
    errs, warn = [], []
    cap, hook = p.get("caption", ""), p.get("hook", "")
    if "#tjr" not in cap.lower().split() and not re.search(r"#TJR\b", cap):
        errs.append("caption missing #TJR")
    if p.get("style", "ice") not in STYLES:
        errs.append(f"style must be one of {list(STYLES)}")
    if len(hook.replace("*", "").split()) > 9:
        warn.append("hook over 9 words - cut it down")
    for field in ("caption", "hook"):
        txt = p.get(field, "")
        if re.search(r"[^\x00-\x7F‘-‟…\U0001F000-\U0001FFFF☀-➿️‍]", txt):
            errs.append(f"{field} has non-English characters")
        if any(w in txt.lower() for w in BANNED_WORDS):
            errs.append(f"{field} reads as negative toward TJR ('{field}' must not hate-farm)")
    try:
        d = yt.parse_time(p["end"]) - yt.parse_time(p["start"])
        if not 15 <= d <= 60:
            errs.append(f"length {d:.1f}s outside 15-60s")
        elif d > 58.5:
            warn.append(f"{d:.1f}s is close to the 60s cap")
    except (KeyError, ValueError):
        errs.append("start/end missing or unreadable")
    return [f"#{i}: {e}" for e in errs], [f"#{i}: {w}" for w in warn]


def load_picks(path):
    picks = json.loads(Path(path).read_text())
    errs, warns = [], []
    for i, p in enumerate(picks, 1):
        e, w = validate(p, i)
        errs += e
        warns += w
    for w in warns:
        print(f"[check] warn  {w}", file=sys.stderr)
    for e in errs:
        print(f"[check] ERROR {e}", file=sys.stderr)
    return picks, errs


def cmd_check(a):
    picks, errs = load_picks(a.picks)
    print(f"{len(picks)} picks, {len(errs)} errors")
    sys.exit(1 if errs else 0)


# ------------------------------------------------------------------ captions

PROFANITY = {"fuck": "F*CK", "fucking": "F*CKING", "fucked": "F*CKED", "shit": "SH*T", "bitch": "B*TCH",
             "motherfucker": "MOTHERF*CKER", "fuckin": "F*CKIN"}


def words_for(clip, work):
    """Word-level timing from faster-whisper; falls back to evenly spread words over segment timing."""
    try:
        from faster_whisper import WhisperModel
        wav = work / ".words.wav"
        yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-ac", "1", "-ar", "16000", str(wav)])
        model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), compute_type="int8")
        segs, _ = model.transcribe(str(wav), word_timestamps=True, vad_filter=True,
                                   initial_prompt="TJR, trading, Nasdaq, NQ, ES, liquidity, prop firm, funded.")
        out = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]
        wav.unlink(missing_ok=True)
        if out:
            return out, "whisper words"
    except Exception as e:  # noqa: BLE001
        print(f"[captions] whisper unavailable ({e}); using segment timing", file=sys.stderr)
    segs, how = yt.gemini_transcribe(clip, work)
    out = []
    for s, e, t in segs or []:
        ws = t.split()
        for j, w in enumerate(ws):
            out.append((s + (e - s) * j / len(ws), s + (e - s) * (j + 1) / len(ws), w))
    return out, how


def clean_word(w, censor):
    core = re.sub(r"[^\w'$%.!?-]", "", w).strip(".,")
    key = re.sub(r"[^a-z]", "", core.lower())
    if censor and key in PROFANITY:
        return PROFANITY[key]
    return core.upper()


def chunks(words, max_words=3, gap=0.35):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w[0] - cur[-1][1] > gap or cur[-1][2][-1:] in ".?!,"):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")")


# Caption looks measured off the reference edits (1080x1920 frame, 1080x1080 picture band at y=420).
STYLES = {
    # ice-teal Montserrat, flat, soft shadow, dead center on the face   (ref: tjrsect)
    "ice":  dict(font="Montserrat ExtraBold", size=112, fill="#74A9AE", sweep=None, outline=0, edge="#0D1A1C",
                 y=960),
    # navy -> sky-blue left-to-right fill as the word is spoken          (ref: tjr_luxury)
    "navy": dict(font="Montserrat ExtraBold", size=92, fill="#172843", sweep="#49AFD2", outline=0,
                 edge="#000000", y=1075),
    # condensed deep teal with a thin dark edge                          (ref: tjr.clips02)
    # white heavy with black edge, a touch smaller, sits mid-frame      (ref: tjr2cold)
    "white": dict(font="Montserrat ExtraBold", size=84, fill="#FFFFFF", sweep=None, outline=5, edge="#000000",
                  y=960),
    "teal": dict(font="Anton", size=104, fill="#0A8FA8", sweep=None, outline=2.5, edge="#062A33", y=960),
}


def build_ass(words, dur, style, censor, hook_title=""):
    """One word on screen at a time, centered on the face, all caps."""
    t = clips.ass_time
    st_ = STYLES[style]
    prim = ass_color(st_["fill"])  # \kf: filled part = primary, rest = secondary
    sec = ass_color(st_["sweep"]) if st_["sweep"] else prim
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
         "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
         "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
         "Alignment, MarginL, MarginR, MarginV, Encoding",
         f"Style: Cap,{st_['font']},{st_['size']},{prim},{sec},{ass_color(st_['edge'])},"
         f"{ass_color('#000000', 0x90)},0,0,0,0,100,100,1,0,1,{st_['outline']},3,5,40,40,0,1",
         f"Style: Hook,Montserrat ExtraBold,58,{ass_color('#FFFFFF')},{ass_color('#FFFFFF')},{ass_color('#000000')},"
         f"{ass_color('#000000', 0x90)},0,0,0,0,100,100,1,0,1,0,2,5,90,90,0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if hook_title:  # sits in the black bar above the picture, so it never covers TJR
        ht = re.sub(r"\*([^*]+)\*", lambda m: f"{{\\c{ass_color(st_['sweep'] or st_['fill'])}}}{m.group(1)}"
                    f"{{\\c{ass_color('#FFFFFF')}}}", hook_title.upper().replace("{", "(").replace("}", ")"))
        L.append(f"Dialogue: 1,{t(0)},{t(min(3.0, dur))},Hook,,0,0,0,,{{\\pos(540,300)\\fad(0,200)}}{ht}")
    words = [w for w in words if clean_word(w[2], censor)]
    for i, (ws, we, w) in enumerate(words):
        if ws >= dur:
            break
        nxt = words[i + 1][0] if i + 1 < len(words) else we + 0.3
        en = min(nxt if nxt - we < 0.6 else we + 0.25, dur)  # hold through tiny gaps, clear on pauses
        tok = clean_word(w, censor)
        fx = f"{{\\pos(540,{st_['y']})\\blur0.6\\fad(40,0)\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)"
        if st_["sweep"]:
            fx += f"\\kf{max(int((we - ws) * 100), 8)}"
        L.append(f"Dialogue: 0,{t(ws)},{t(en)},Cap,,0,0,0,,{fx}}}{tok}")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ cut

GRADE = "eq=contrast=1.12:saturation=1.06:gamma=0.97,unsharp=5:5:0.6"


def frame_filter(clip, dur, layout, zoom=None):
    """'square' (reference look): face-tracked 1:1 picture in a black 9:16 frame.
    'face': full-height face-tracked 9:16.  'fit': whole 16:9 frame in the band (charts)."""
    w, h = map(int, yt.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(clip)]).stdout.strip().split(",")[:2])
    if layout == "fit":
        return (f"scale={W}:-2,{GRADE},pad={W}:{H}:0:(oh-ih)/2:black,setsar=1", "16:9 fit in black frame")
    side = min(w, h)
    crop_w = side if layout == "square" else int(h * 9 / 16) // 2 * 2
    if w > crop_w:
        plan = clips.face_track(clip, dur, w, h, crop_w)
        x = str(int(plan[-1][1]))
        for i in range(len(plan) - 2, -1, -1):
            x = f"if(lt(t,{plan[i + 1][0]:.3f}),{int(plan[i][1])},{x})"
        how = f"face-tracked over {len(plan)} shot(s)"
    else:
        x, how = "0", "centered"
    ch = side if layout == "square" else h
    y = f"(ih-{ch})/2"
    zw, zh = (W, W) if layout == "square" else (W, H)
    zf = (f",scale=w='2*trunc({zw}*({zoom})/2)':h='2*trunc({zh}*({zoom})/2)':eval=frame:flags=lanczos,"
          f"crop={zw}:{zh}:(iw-{zw})/2:(ih-{zh})/2") if zoom else ""
    if layout == "square":
        return (f"crop={crop_w}:{ch}:'{x}':{y},scale={W}:{W}:flags=lanczos{zf},{GRADE},"
                f"pad={W}:{H}:0:420:black,setsar=1", f"1:1 band, {how}")
    return (f"crop={crop_w}:{h}:'{x}':0,scale={W}:{H}:flags=lanczos{zf},{GRADE},setsar=1", f"full 9:16, {how}")


def tighten(clip, words, work, name, gap=0.4, pad=0.12):
    """Drop silences longer than `gap` (never inside a word). Returns new clip, remapped words, cut times."""
    keep, a = [], 0.0
    for (s0, e0, _), (s1, _, _) in zip(words, words[1:]):
        if s1 - e0 > gap:
            keep.append((a, e0 + pad))
            a = s1 - pad
    dur = float(yt.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        str(clip)]).stdout.strip())
    keep.append((a, dur))
    if len(keep) == 1:
        return clip, words, []
    parts, labels = [], ""
    for i, (x0, x1) in enumerate(keep):
        parts.append(f"[0:v]trim={x0:.3f}:{x1:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={x0:.3f}:{x1:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels += f"[v{i}][a{i}]"
    out = work / f".{name}.tight.mp4"
    yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-filter_complex",
            ";".join(parts) + f";{labels}concat=n={len(keep)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "aac", "-b:a", "256k", str(out)])
    shift, cuts, new, t_acc = [], [], [], 0.0
    for x0, x1 in keep:
        shift.append((x0, x1, t_acc - x0))
        t_acc += x1 - x0
        cuts.append(t_acc)
    for ws, we, w in words:
        for x0, x1, d in shift:
            if x0 - 1e-3 <= ws <= x1:
                new.append((ws + d, min(we, x1) + d, w))
                break
    clip.unlink(missing_ok=True)
    return out, new, cuts[:-1]


def zoom_expr(cuts, dur, every=5.0, amount=1.08):
    """Alternate 1.00 / 1.08 at each jump cut (or every ~5s with no cuts): punch-ins that read as intentional."""
    marks = [c for c in cuts if c > 1.0] or [every * k for k in range(1, int(dur // every) + 1)]
    expr = f"{amount if len(marks) % 2 else 1.0}"
    for i in range(len(marks) - 1, -1, -1):
        expr = f"if(lt(t,{marks[i]:.3f}),{amount if i % 2 else 1.0},{expr})"
    return expr


FILM = "eq=contrast=1.16:saturation=0.92:gamma=0.96,vignette=angle=PI/4.5,noise=alls=7:allf=t,unsharp=5:5:0.5"


def square_piece(src, ss, dur, dest, face=True):
    """One shot of the montage: face-tracked 1:1, 1080x1080, film grade, 30fps, no audio."""
    tmp = dest.with_suffix(".raw.mp4")
    yt.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", str(src), "-t", f"{dur:.3f}", "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", str(tmp)])
    w, h = map(int, yt.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(tmp)]).stdout.strip().split(",")[:2])
    side = min(w, h)
    x = (w - side) // 2
    if face and w > side:
        plan = clips.face_track(tmp, dur, w, h, side)
        x = int(sorted(p_[1] for p_ in plan)[len(plan) // 2])
    yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-vf",
            f"crop={side}:{side}:{x}:(ih-{side})/2,scale={W}:{W}:flags=lanczos,{FILM},fps=30,setsar=1",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", str(dest)])
    tmp.unlink(missing_ok=True)


def montage_video(p, clip, dur, work, name):
    """Hook on camera, then fast cuts through TJR's own lifestyle footage. Returns a silent 1080x1080 mp4."""
    hook_s = float(p.get("hook_secs", 3.0))
    step = 60 / float(p["bpm"]) * int(p.get("beats_per_cut", 2)) if p.get("bpm") else float(p.get("cut", 1.2))
    pools = []
    for i, b in enumerate(p["broll"]):
        s0 = yt.parse_time(b["start"])
        ln = float(b.get("len", 8))
        pools.append([clips.cut_segment(b["src"], s0, s0 + ln, work, f"{name}.b{i}"), 0.0, ln])
    pieces, t, k = [], 0.0, 0
    first = min(hook_s, dur)
    pieces.append((clip, 0.0, first, True))
    t = first
    while t < dur - 0.05:
        d = min(step, dur - t)
        pool = pools[k % len(pools)]
        if pool[1] + d > pool[2]:
            pool[1] = 0.0
        pieces.append((pool[0], pool[1], d, True))
        pool[1] += d + 0.4  # skip a little so repeats of a pool never show the same frames
        t += d
        k += 1
    if p.get("end_on_tjr", True) and dur > hook_s + 4:  # land the final line back on his face
        tail = min(2.0, step * 2)
        pieces[-1:] = []
        while sum(x[2] for x in pieces) > dur - tail + 0.01:
            pieces.pop()
        used = sum(x[2] for x in pieces)
        pieces.append((clip, used, dur - used, True))
    lst = work / f"{name}.concat.txt"
    files = []
    for i, (src, ss, d, face) in enumerate(pieces):
        f = work / f"{name}.p{i:03d}.mp4"
        square_piece(src, ss, d, f, face)
        files.append(f)
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    out = work / f"{name}.montage.mp4"
    yt.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])
    for f in files:
        f.unlink()
    for pool in pools:
        pool[0].unlink(missing_ok=True)
    lst.unlink()
    return out, f"montage: {len(pieces)} shots, {step:.2f}s cuts"


def audio_filter(p, music_idx):
    """TJR's voice on top. Optional music under it, ducked whenever he talks."""
    if not p.get("music"):
        return "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    vol = 10 ** (float(p.get("music_db", -9)) / 20)
    off = float(p.get("music_start", 0))
    return (f"[0:a]asplit[v1][v2];[{music_idx}:a]atrim=start={off},asetpts=PTS-STARTPTS,volume={vol:.3f}[m];"
            f"[m][v1]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[md];"
            f"[v2][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")


def cut_one(p, day_dir, censor):
    start, end = yt.parse_time(p["start"]), yt.parse_time(p["end"])
    dur = end - start
    name = p["name"]
    work = day_dir / ".work"
    work.mkdir(parents=True, exist_ok=True)
    clip = clips.cut_segment(p["src"], start, end, work, name)
    words, how = words_for(clip, work)
    cuts = []
    if p.get("tighten", True) and not p.get("broll") and len(words) > 2:
        clip, words, cuts = tighten(clip, words, work, name)
        dur = float(yt.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            str(clip)]).stdout.strip())
        how += f", {len(cuts)} silence cut(s)"
    ass = work / f"{name}.ass"
    ass.write_text(build_ass(words, dur, p.get("style", "ice"), censor,
                             p.get("hook", "") if p.get("hook_title") else ""))
    subs = f"ass='{ass}':fontsdir='{FONTS}'"
    inputs = ["-i", str(clip)]
    if p.get("broll"):
        vid, framing = montage_video(p, clip, dur, work, name)
        inputs += ["-i", str(vid)]
        vgraph = f"[1:v]pad={W}:{H}:0:420:black,setsar=1,{subs}[vout]"
        music_idx = 2
    else:
        zoom = zoom_expr(cuts, dur) if p.get("zoom", True) else None
        vf, framing = frame_filter(clip, dur, p.get("layout", "square"), zoom)
        vgraph = f"[0:v]{vf},{subs}[vout]"
        music_idx = 1
    if p.get("music"):
        inputs += ["-i", str(Path(p["music"]).expanduser())]
    dest = day_dir / f"{name}.mp4"
    yt.run(["ffmpeg", "-y", "-v", "error", *inputs,
            "-filter_complex", vgraph + ";" + audio_filter(p, music_idx),
            "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}", "-r", "30",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(dest)])
    cover = day_dir / f"{name}.cover.jpg"  # this clip's own frame: matching, never repeated
    yt.run(["ffmpeg", "-y", "-v", "error", "-ss", str(min(p.get("cover_at", 0.6), dur - 0.1)), "-i", str(dest),
            "-frames:v", "1", "-q:v", "2", str(cover)])
    sheet = work / f"{name}.preview.jpg"
    yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(dest), "-vf",
            f"fps={8 / dur:.4f},scale=216:-2,tile=8x1:padding=6", "-frames:v", "1", str(sheet)])
    clip.unlink(missing_ok=True)
    print(f"[cut] {name}: {dur:.1f}s, {framing}, captions: {how}", file=sys.stderr)
    return dest, cover, sheet, dur


def cmd_cut(a):
    picks, errs = load_picks(a.picks)
    if errs and not a.force:
        yt.die(f"{len(errs)} rule errors - fix picks.json (or --force to cut anyway, never to post)")
    day = a.day or dt.date.today().isoformat()
    day_dir = OUT / day
    day_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    mf = day_dir / "manifest.json"
    done = {r["file"]: r for r in json.loads(mf.read_text())} if mf.exists() else {}
    for i, p in enumerate(picks, 1):
        p.setdefault("name", f"{day}-{i:02d}-" + yt.slugify(p.get("hook", "clip").replace("*", ""), 40))
        f = f"{p['name']}.mp4"
        if f in done and (day_dir / f).exists() and not a.redo:
            rows.append(done[f])
            continue
        try:
            dest, cover, sheet, dur = cut_one(p, day_dir, not a.no_censor)
        except (subprocess.CalledProcessError, RuntimeError) as e:
            print(f"[cut] FAILED {p['name']}: {e}", file=sys.stderr)
            continue
        vid = clips.video_id(p["src"])
        s = int(yt.parse_time(p["start"]))
        rows.append({"n": i, "file": dest.name, "cover": cover.name, "preview": str(sheet), "seconds": round(dur, 1),
                     "source_title": p.get("source_title", ""),
                     "source": f"https://youtu.be/{vid}?t={s}" if yt.is_url(p["src"]) else p["src"],
                     "start": p["start"], "end": p["end"], "hook": p.get("hook", "").replace("*", ""),
                     "caption": p["caption"], "score": p.get("score", ""), "reason": p.get("reason", ""), "yt_title": p.get("yt_title") or p.get("hook", "").replace("*", "")})
        mf.write_text(json.dumps(rows, indent=1))
    write_manifest(day_dir, rows)


def write_manifest(day_dir, rows):
    (day_dir / "manifest.json").write_text(json.dumps(rows, indent=1))
    with open(day_dir / "manifest.csv", "w", newline="") as fh:
        cols = ["n", "file", "cover", "seconds", "score", "reason", "source", "start", "end", "hook", "yt_title",
                "caption", "views_48h", "payout",
                "tiktok_url", "shorts_url", "reels_url", "submitted"]
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow(r)
    md = [f"# TJR clips - {day_dir.name}", "",
          "Post -> submit the link in Content Rewards **within 30 minutes**. Tick it off in manifest.csv.", ""]
    for r in rows:
        md += [f"## {r['n']:02d}. {r['hook']}", f"- **File:** `{r['file']}`  (cover: `{r['cover']}`, {r['seconds']}s)",
               f"- **Source:** {r['source']}  `{r['start']} -> {r['end']}`",
               f"- **Score:** {r.get('score', '')}/10 - {r.get('reason', '')}",
               f"- **Shorts title:** {r['yt_title']} #TJR", "- **Caption (TikTok / Reels / Shorts description):**",
               "", "```", r["caption"], "```", ""]
    (day_dir / "CLIPS.md").write_text("\n".join(md))
    print(day_dir / "CLIPS.md")


# ------------------------------------------------------------------ main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("pull")
    pl.add_argument("--channels", nargs="*")
    pl.add_argument("-n", type=int, default=15, help="latest N per channel tab")
    pl.add_argument("--min-minutes", type=float, default=3, help="skip Shorts / tiny uploads")
    pl.set_defaults(fn=cmd_pull)
    s = sub.add_parser("scan")
    s.add_argument("src", nargs="*", help="URLs (default: everything in sources.json)")
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("--per-video", type=int, default=6)
    s.add_argument("--min", type=float, default=18)
    s.add_argument("--target", type=float, default=38)
    s.add_argument("--max", type=float, default=58)
    s.set_defaults(fn=cmd_scan)
    c = sub.add_parser("cut")
    c.add_argument("picks")
    c.add_argument("--day", help="output folder name (default: today)")
    c.add_argument("--redo", action="store_true", help="re-cut clips already in the manifest")
    c.add_argument("--no-censor", action="store_true", help="show swear words uncensored on screen")
    c.add_argument("--force", action="store_true")
    c.set_defaults(fn=cmd_cut)
    k = sub.add_parser("check")
    k.add_argument("picks")
    k.set_defaults(fn=cmd_check)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
