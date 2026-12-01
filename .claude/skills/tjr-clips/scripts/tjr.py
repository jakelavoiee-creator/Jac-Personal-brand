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
    if not hook:
        errs.append("no hook title")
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


def build_ass(words, dur, hook, censor):
    t = clips.ass_time
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
         "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
         "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
         "Alignment, MarginL, MarginR, MarginV, Encoding",
         f"Style: Cap,Montserrat Black,{CAP_SIZE},{ass_color(WHITE)},{ass_color(WHITE)},{ass_color(BLACK)},"
         f"{ass_color(BLACK, 0x60)},0,0,0,0,100,100,1,0,1,9,4,2,70,70,{CAP_Y},1",
         # hook: black text on a white box reads loudest on any footage; green accent word
         f"Style: Hook,Anton,{HOOK_SIZE},{ass_color(BLACK)},{ass_color(BLACK)},{ass_color(WHITE)},"
         f"{ass_color(WHITE)},0,0,0,0,100,100,1,0,3,18,0,8,80,80,{HOOK_Y},1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if hook:
        h = hook.upper().replace("{", "(").replace("}", ")")
        parts = h.split()
        if len(parts) > 4:
            mid = (len(parts) + 1) // 2
            h = " ".join(parts[:mid]) + "\\N" + " ".join(parts[mid:])
        h = re.sub(r"\*([^*]+)\*", lambda m: f"{{\\3c{ass_color(GREEN)}\\c{ass_color(BLACK)}}}"
                   f"{m.group(1)}{{\\3c{ass_color(WHITE)}}}", h)
        # pop in over the first 150ms so motion lands in frame 1
        L.append(f"Dialogue: 1,{t(0)},{t(dur)},Hook,,0,0,0,,"
                 f"{{\\fscx120\\fscy120\\t(0,150,\\fscx100\\fscy100)}}{h}")
    for ch in chunks(words):
        toks = [clean_word(w[2], censor) for w in ch]
        if not any(toks):
            continue
        c_end = min(ch[-1][1] + 0.25, dur)
        for j, w in enumerate(ch):
            st = max(w[0] if j else ch[0][0], 0)
            en = ch[j + 1][0] if j + 1 < len(ch) else c_end
            if st >= dur or en <= st:
                continue
            txt = []
            for k, tok in enumerate(toks):
                if k == j:
                    txt.append(f"{{\\c{ass_color(GREEN)}\\fscx110\\fscy110}}{tok}{{\\c{ass_color(WHITE)}"
                               f"\\fscx100\\fscy100}}")
                else:
                    txt.append(tok)
            pop = "{\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}" if j == 0 else ""
            L.append(f"Dialogue: 0,{t(st)},{t(min(en, dur))},Cap,,0,0,0,,{pop}{' '.join(txt)}")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ cut

def frame_filter(clip, dur, layout):
    w, h = map(int, yt.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(clip)]).stdout.strip().split(",")[:2])
    if w / h <= 9 / 16 + 0.01:
        return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1", "native vertical"
    if layout == "fit":
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=30:3,eq=brightness=-0.28[bg];[b]scale={W}:-2[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1",
                "fit over blurred fill")
    crop_w = int(h * 9 / 16) // 2 * 2
    plan = clips.face_track(clip, dur, w, h, crop_w)
    x = str(int(plan[-1][1]))
    for i in range(len(plan) - 2, -1, -1):
        x = f"if(lt(t,{plan[i + 1][0]:.3f}),{int(plan[i][1])},{x})"
    return (f"crop={crop_w}:{h}:'{x}':0,scale={W}:{H}:flags=lanczos,setsar=1",
            f"face-tracked over {len(plan)} shot(s)")


def cut_one(p, day_dir, censor):
    start, end = yt.parse_time(p["start"]), yt.parse_time(p["end"])
    dur = end - start
    name = p["name"]
    work = day_dir / ".work"
    work.mkdir(parents=True, exist_ok=True)
    clip = clips.cut_segment(p["src"], start, end, work, name)
    words, how = words_for(clip, work)
    vf, framing = frame_filter(clip, dur, p.get("layout", "face"))
    ass = work / f"{name}.ass"
    ass.write_text(build_ass(words, dur, p.get("hook", ""), censor))
    vf += f",ass='{ass}':fontsdir='{FONTS}'"
    dest = day_dir / f"{name}.mp4"
    yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-filter_complex", vf, "-r", "30",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", str(dest)])
    cover = day_dir / f"{name}.cover.jpg"  # this clip's own frame + hook: matching, never repeated
    yt.run(["ffmpeg", "-y", "-v", "error", "-ss", str(min(p.get("cover_at", 0.6), dur - 0.1)), "-i", str(dest),
            "-frames:v", "1", "-q:v", "2", str(cover)])
    sheet = work / f"{name}.preview.jpg"
    yt.run(["ffmpeg", "-y", "-v", "error", "-i", str(dest), "-vf",
            f"fps={5 / dur:.4f},scale=216:-2,tile=5x1:padding=6", "-frames:v", "1", str(sheet)])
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
        except subprocess.CalledProcessError as e:
            print(f"[cut] FAILED {p['name']}: {e}", file=sys.stderr)
            continue
        vid = clips.video_id(p["src"])
        s = int(yt.parse_time(p["start"]))
        rows.append({"n": i, "file": dest.name, "cover": cover.name, "preview": str(sheet), "seconds": round(dur, 1),
                     "source_title": p.get("source_title", ""),
                     "source": f"https://youtu.be/{vid}?t={s}" if yt.is_url(p["src"]) else p["src"],
                     "start": p["start"], "end": p["end"], "hook": p.get("hook", "").replace("*", ""),
                     "caption": p["caption"], "yt_title": p.get("yt_title") or p.get("hook", "").replace("*", "")})
        mf.write_text(json.dumps(rows, indent=1))
    write_manifest(day_dir, rows)


def write_manifest(day_dir, rows):
    (day_dir / "manifest.json").write_text(json.dumps(rows, indent=1))
    with open(day_dir / "manifest.csv", "w", newline="") as fh:
        cols = ["n", "file", "cover", "seconds", "source", "start", "end", "hook", "yt_title", "caption",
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
