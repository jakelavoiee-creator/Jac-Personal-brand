#!/usr/bin/env python3
"""finish.py: the creative finishing pass on a graded edit: captions, sound design, music. Needs only FFmpeg + Python
(no HyperFrames, no internet), so it runs the same on Windows, macOS and Linux.

  python3 finish.py --project P --video graded.mp4 --out finished.mp4 [--captions keywords|full|none] [--style auto|punch|luxe|clean]
                    [--sfx on|off] [--music NAME|auto|none] [--instruction "..."]

CAPTIONS  word-timed from the transcript mapped through the EDL. 'keywords' = only the words that carry the message
          (numbers, offers, brand, words from the instruction), one card at a time with a pop; 'full' = short groups.
          Burned with libass (subtitles filter) using the bundled fonts.
SOUND     whoosh on cuts (peak ON the cut), soft pop when a keyword card lands (1 frame after), riser into the payoff
          keyword + impact on it. Uses licensed files you drop in PROJECT/sfx/ (names starting whoosh/pop/riser/impact/
          click) and otherwise built-in synthesized sounds. Density follows the emotion (calm films get less).
MUSIC     a project music file fitted to the edit (music.py: best window, ends on a bar) and ducked under the voice
          with a sidechain compressor. 'auto' uses the only/first music file in the project; none if there is none.
"""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
from medialib import Workspace, run, ffpath

SR = 48000
STOP = set("the a an and or but so to of in on at for with is are was were be been it this that you i we they he she my your our their just really "
           "very get got go going gonna can will would do does did not no yes yeah okay ok what up hey bro um uh like me us them his her its as if then than "
           "there here when where who how why all any some more most other into from by about over after before also only too out off".split())
NUMWORDS = set("one two three four five six seven eight nine ten twenty hundred thousand million half double free percent".split())
SALES = set("free offer deal price sale buy get gift limited today now new launch drop exclusive premium luxury".split())
CAP_GAP = {"fast": 0.9, "standard": 1.5, "luxury": 2.4, "emotional": 3.0}
SFX_GAP = {"fast": 1.2, "standard": 2.2, "luxury": 4.0, "emotional": None}


def style_family(emotion):
    if emotion in ("luxury", "calm", "awe", "desire"): return "luxury"
    if emotion in ("sadness", "loneliness", "intimacy", "nostalgia", "hope", "trust"): return "emotional"
    if emotion in ("urgency", "motivation", "playfulness", "anger", "surprise", "joy"): return "fast"
    return "standard"


# ------------------------------------------------------------------ words on the timeline
def timeline_words(ws, edl):
    out, T = [], 0.0
    for c in edl["clips"]:
        a, b, sp = float(c["in"]), float(c["out"]), float(c.get("speed", 1.0))
        m = ws.media(c["media"])
        if m and c.get("audio", True):
            for w in ws.db.execute("select s,e,w from words where media_id=? and s>=? and e<=? order by s", (m["id"], a - 0.02, b + 0.02)):
                out.append(dict(s=round(T + (w["s"] - a) / sp, 3), e=round(T + (w["e"] - a) / sp, 3), w=w["w"].strip()))
        T += (b - a) / sp
    return out, T


def clean(w): return re.sub(r"[^\w$%'-]", "", w).strip("'-")


def apply_vocab(words, vocab):
    """Fix what speech recognition mishears (brand names, products, slang) before anything is shown on screen."""
    if not vocab: return words
    keys = sorted(((k.lower().split(), v) for k, v in vocab.items()), key=lambda kv: -len(kv[0]))
    out, i = [], 0
    while i < len(words):
        hit = None
        for ks, v in keys:
            seg = [clean(w["w"]).lower() for w in words[i:i + len(ks)]]
            if seg == ks: hit = (ks, v); break
        if hit:
            ks, v = hit; vt = v.split(); a, b = words[i]["s"], words[i + len(ks) - 1]["e"]
            for k, t in enumerate(vt):   # spread the corrected words over the original time span
                out.append(dict(s=round(a + (b - a) * k / len(vt), 3), e=round(a + (b - a) * (k + 1) / len(vt), 3), w=t, fixed=True))
            i += len(ks)
        else: out.append(words[i]); i += 1
    return out


def word_score(w, hints, fixed=False):
    lw = clean(w).lower()
    if fixed: return 3.0            # a corrected brand/product word always counts, even 'Too' in 'Too Creative' 
    if not lw or lw in STOP: return 0.0
    s = 0.0
    if re.search(r"\d", lw): s += 3.0
    elif lw in NUMWORDS: s += 2.0 if lw in ("free", "half", "double", "percent") else 1.5   # 'one' alone is not a message
    if lw in SALES: s += 2.5
    if lw in hints: s += 2.5
    if lw in ("aura", "miami"): s += 2.0
    if len(lw) >= 6: s += 1.0
    elif len(lw) >= 4: s += 0.5
    return s


def keyword_cards(words, fam, hints, dur):
    """Pick the words that carry the message; merge neighbours into short phrases ('GET ONE FREE'); keep spacing."""
    sc = [word_score(w["w"], hints, w.get("fixed", False)) for w in words]
    cands, i = [], 0
    while i < len(words):
        if sc[i] >= 1.5:
            j = i
            while j + 1 < len(words) and j - i < 2 and words[j + 1]["s"] - words[j]["e"] < 0.25 and (sc[j + 1] > 0 or clean(words[j + 1]["w"]).lower() in ("the", "to", "for", "a")):
                j += 1
            while j > i and sc[j] == 0: j -= 1          # don't end a phrase on a filler word
            text = " ".join(clean(w["w"]) for w in words[i:j + 1])
            if sum(sc[i:j + 1]) >= 2.5: cands.append(dict(s=words[i]["s"], e=words[j]["e"], text=text, score=sum(sc[i:j + 1]), payoff=False))
            i = j + 1
        else: i += 1
    gap = CAP_GAP[fam]; chosen = []
    for c in sorted(cands, key=lambda c: -c["score"]):
        if all(abs(c["s"] - x["s"]) >= gap for x in chosen): chosen.append(c)
    chosen.sort(key=lambda c: c["s"])
    for k, c in enumerate(chosen):
        nxt = chosen[k + 1]["s"] - 0.04 if k + 1 < len(chosen) else dur
        c["e"] = round(min(nxt, max(c["e"] + 0.45, c["s"] + 0.9)), 3); c["s"] = round(max(0.0, c["s"] - 0.04), 3)
    if not any(c["s"] < 2.5 for c in chosen):   # a text hook in the first seconds (sound-off viewers decide fast)
        early = [(sc[i], i) for i, w in enumerate(words) if w["s"] < 2.5 and sc[i] > 0]
        if early:
            _, i = max(early); j = i
            while j + 1 < len(words) and j - i < 1 and words[j + 1]["s"] < 2.8 and sc[j + 1] > 0: j += 1
            nxt = min([c["s"] for c in chosen] + [dur]) - 0.04
            chosen.insert(0, dict(s=round(max(0, words[i]["s"] - 0.04), 3), e=round(min(nxt, max(words[j]["e"] + 0.5, words[i]["s"] + 1.0)), 3),
                                  text=" ".join(clean(w["w"]) for w in words[i:j + 1]), score=sum(sc[i:j + 1]), payoff=False, hook=True))
    late = [c for c in chosen if c["s"] > dur * 0.55]
    if late: max(late, key=lambda c: c["score"])["payoff"] = True
    return chosen


def full_groups(words, maxw=3, maxc=18):
    groups, cur = [], []
    for w in words:
        t = " ".join(x["w"] for x in cur + [w])
        if cur and (len(cur) >= maxw or len(t) > maxc or w["s"] - cur[-1]["e"] > 0.35 or cur[-1]["w"].endswith((".", "?", "!", ","))):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    out = []
    for k, g in enumerate(groups):
        e = groups[k + 1][0]["s"] - 0.02 if k + 1 < len(groups) else g[-1]["e"] + 0.4
        out.append(dict(s=round(g[0]["s"] - 0.03, 3), e=round(max(e, g[0]["s"] + 0.5), 3), text=" ".join(clean(x["w"]) for x in g), words=g, payoff=False))
    return out


# ------------------------------------------------------------------ ASS captions
def ass_time(t):
    t = max(0.0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def build_ass(cards, W, H, style, mode, hints, accent="&H006CB3D9"):   # accent = brand gold (BGR)
    vertical = H > W
    y = int(H * (0.70 if vertical else 0.80))
    if style == "luxe":
        font, size, bold, up = "Boska", int(H * (0.072 if vertical else 0.11)), 0, False
    elif style == "clean":
        font, size, bold, up = "Satoshi Medium", int(H * (0.040 if vertical else 0.055)), 0, False
    else:
        font, size, bold, up = "Cabinet Grotesk Black", int(H * (0.068 if vertical else 0.10)), 0, True
    if mode == "full" and style != "clean": size = int(size * 0.72)
    border = "3" if style == "clean" else "1"
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
         "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         f"Style: Cap,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,{bold},0,0,0,100,100,{-1 if up else 0},0,{border},{1.5 if style != 'clean' else 8},{3 if style != 'clean' else 0},5,{int(W * 0.08)},{int(W * 0.08)},0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    x = W // 2
    for c in cards:
        txt = c["text"].upper() if up else c["text"]
        if mode == "full":   # colour the strongest word of the group
            ws_ = txt.split(); best = max(range(len(ws_)), key=lambda i: word_score(ws_[i], hints)) if ws_ else 0
            if ws_ and word_score(ws_[best], hints) >= 2: ws_[best] = "{\\c" + accent + "&}" + ws_[best] + "{\\c&H00FFFFFF&}"
            txt = " ".join(ws_)
        elif word_score(c["text"], hints) >= 3 or c.get("payoff"):
            txt = "{\\c" + accent + "&}" + txt
        if style == "luxe":
            anim = f"{{\\an5\\fad(220,220)\\move({x},{y + int(H * 0.012)},{x},{y},0,380)\\blur0.6}}"
        elif style == "clean":
            anim = f"{{\\an5\\pos({x},{y})\\fad(80,80)}}"
        else:
            big = 118 if c.get("payoff") else 108
            anim = f"{{\\an5\\pos({x},{y})\\fad(30,90)\\fscx62\\fscy62\\t(0,110,\\fscx{big}\\fscy{big})\\t(110,200,\\fscx100\\fscy100)}}"
        L.append(f"Dialogue: 0,{ass_time(c['s'])},{ass_time(c['e'])},Cap,,0,0,0,,{anim}{txt}")
    return "\n".join(L) + "\n", y / H


# ------------------------------------------------------------------ sound design
def _env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4))


def _lp(x, fc):   # one-pole low-pass, fc may be an array (sweep)
    fc = np.broadcast_to(np.asarray(fc, float), x.shape); k = 1 - np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)): acc += k[i] * (x[i] - acc); y[i] = acc
    return y


def synth(kind, seed=0):
    rng = np.random.default_rng(seed)
    if kind == "whoosh":      # 0.42 s air sweep, loudest at 0.30 s (the cut)
        n = int(0.42 * SR); t = np.arange(n) / SR; peak = 0.30
        noise = rng.standard_normal(n); fc = 400 + 5200 * np.exp(-((t - peak) / 0.09) ** 2)
        x = _lp(noise, fc) - _lp(noise, fc * 0.25); env = np.exp(-((t - peak) / 0.11) ** 2)
        return (x * env), peak
    if kind == "pop":
        n = int(0.09 * SR); t = np.arange(n) / SR; f = 520 * np.exp(-t * 28) + 260
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.03) + 0.15 * rng.standard_normal(n) * _env(n, 0.0005, 0.004)
        return x, 0.002
    if kind == "impact":
        n = int(0.9 * SR); t = np.arange(n) / SR; f = 70 * np.exp(-t * 3) + 38
        x = 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 0.35) + 0.35 * _lp(rng.standard_normal(n), 900) * _env(n, 0.001, 0.08)
        return x, 0.003
    if kind == "riser":       # 1.6 s, ends at its last sample (aligned 1 frame before the payoff)
        n = int(1.6 * SR); t = np.arange(n) / SR; f = 180 * (12 ** (t / t[-1]))
        x = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * _lp(rng.standard_normal(n), 300 + 4000 * t / t[-1])
        return x * (t / t[-1]) ** 2.2, 1.6
    if kind == "click":
        n = int(0.03 * SR); return rng.standard_normal(n) * _env(n, 0.0003, 0.003), 0.0003
    raise ValueError(kind)


def sfx_bank(ws):
    """Licensed user files win (PROJECT/sfx/whoosh*.wav ...). Otherwise synthesize once into the cache."""
    bank = {}
    user = ws.root / "sfx"
    for kind in ("whoosh", "pop", "impact", "riser", "click"):
        files = sorted(user.glob(f"{kind}*")) if user.exists() else []
        files = [f for f in files if f.suffix.lower() in (".wav", ".mp3", ".aif", ".aiff", ".flac", ".m4a", ".ogg")]
        if files: bank[kind] = [(str(f), {"whoosh": 0.25, "riser": None}.get(kind, 0.0), "user") for f in files]; continue
        out = []
        for v in range(3):
            p = ws.out("cache", "sfx_synth", f"{kind}_{v}.wav")
            x, peak = synth(kind, seed=v)
            if not p.exists():
                import soundfile as sf
                sf.write(str(p), (x / (np.abs(x).max() + 1e-9) * 0.9).astype(np.float32), SR)
            out.append((str(p), peak, "synth"))
        bank[kind] = out
    return bank


def dur_of(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout or 0)


def place_sfx(bank, cuts, cards, fam, dur, fps=30):
    ev = []; gap = SFX_GAP[fam]; fr = 1 / fps
    if gap is not None:
        last = -9
        for k, c in enumerate(cuts):
            if c - last >= gap and 0.3 < c < dur - 0.3:
                f, peak, _ = bank["whoosh"][k % len(bank["whoosh"])]
                ev.append(dict(kind="whoosh", file=f, at=round(c - peak, 3), gain=-17, why=f"cut at {c:.2f}s (peak on the cut)")); last = c
    if fam != "emotional":
        for k, c in enumerate(cards):
            if c.get("payoff"): continue
            f, peak, _ = bank["pop"][k % len(bank["pop"])]
            ev.append(dict(kind="pop", file=f, at=round(c["s"] + fr - peak, 3), gain=-21, why=f"keyword '{c['text']}' lands"))
    pay = [c for c in cards if c.get("payoff")]
    if pay:
        p = pay[0]; f, _, src = bank["riser"][0]
        rl = 1.6 if src == "synth" else dur_of(f)
        ev.append(dict(kind="riser", file=f, at=round(max(0, p["s"] - fr - rl), 3), gain=-20, why=f"builds into the payoff '{p['text']}'"))
        f, peak, _ = bank["impact"][0]
        ev.append(dict(kind="impact", file=f, at=round(p["s"] + fr - peak, 3), gain=-15, why=f"payoff '{p['text']}' (1 frame after the picture)"))
    return sorted([e for e in ev if e["at"] >= 0], key=lambda e: e["at"])


# ------------------------------------------------------------------ main
def finish(ws, video, out, plan, edl, captions="keywords", style="auto", sfx="on", music="auto", instruction=""):
    info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-show_entries", "format=duration", "-of", "json", str(video)]).stdout)
    W, H = info["streams"][0]["width"], info["streams"][0]["height"]; dur = float(info["format"]["duration"])
    emotion = plan.get("emotion", "confidence"); fam = style_family(emotion)
    meta = set("keep blooper bloopers start end show make edit video reel reels short caption captions music sound confident premium personality "
               "offer post platform instagram tiktok want please beginning ending feel feeling style fast slow clean".split())
    hints = {w for w in re.findall(r"[a-z0-9]+", (instruction or "").lower()) if w not in STOP and w not in NUMWORDS and w not in meta and len(w) > 2}
    words, _ = timeline_words(ws, edl) if plan.get("mode") != "montage" else ([], dur)
    vf_ = ws.root / "vocab.json"
    vocab = json.loads(vf_.read_text(encoding="utf-8")).get("fix", {}) if vf_.exists() else {}
    words = apply_vocab(words, vocab)
    plan["words"] = [dict(s=w["s"], e=w["e"], w=w["w"]) for w in words]
    if style == "auto":
        style = "luxe" if fam == "luxury" else "clean" if fam == "emotional" else "punch"
    cards = []
    if captions == "keywords" and words: cards = keyword_cards(words, fam, hints, dur)
    elif captions == "full" and words: cards = full_groups(words)
    report = dict(captions=captions, style=style, cards=[dict(s=c["s"], e=c["e"], text=c["text"]) for c in cards], sfx=[], music=None)
    tmp = ws.out("renders", "tmp", "finish"); tmp.mkdir(parents=True, exist_ok=True)
    vf = []
    import aesthetic as aes
    if style in aes.STYLES and words and captions != "none":   # aesthetic engine: per-word animated phrases over the whole transcript
        assf = tmp / "captions.ass"; assf.write_text(aes.render(words, W, H, style, t_end=dur), encoding="utf-8")
        vf.append(f"subtitles=filename='{ffpath(assf)}':fontsdir='{ffpath(SKILL / 'assets' / 'fonts' / 'lib')}'")
        report["cards"] = [dict(s=g[0]["s"], e=g[-1]["e"], text=" ".join(w["w"] for w in g)) for g in aes.groups(aes.merge_tokens(words), aes.STYLES[style]["group"])]
        plan["captions_timeline"] = [dict(s=c["s"], e=c["e"], text=c["text"], y=0.80 if W > H else 0.74) for c in report["cards"]]
        cards = []
    if cards:
        ass, yfrac = build_ass(cards, W, H, style, captions, hints)
        assf = tmp / "captions.ass"; assf.write_text(ass, encoding="utf-8")
        vf.append(f"subtitles=filename='{ffpath(assf)}':fontsdir='{ffpath(SKILL / 'assets' / 'fonts')}'")
        plan["captions_timeline"] = [dict(s=c["s"], e=c["e"], text=c["text"], y=yfrac) for c in cards]
    # timeline cuts for whooshes (A-roll piece joins and b-roll in/outs)
    cuts, acc = [], 0.0
    for c in edl["clips"][:-1]:
        acc += (float(c["out"]) - float(c["in"])) / float(c.get("speed", 1.0)); cuts.append(round(acc, 3))
    for b in edl.get("broll", []): cuts += [float(b["at"]), float(b["at"]) + float(b["dur"])]
    cuts = sorted(set(round(c, 3) for c in cuts))
    events = place_sfx(sfx_bank(ws), cuts, cards, fam, dur) if sfx == "on" else []
    report["sfx"] = events
    # music bed (talking edits; montages already carry their music from conform)
    bed = None
    if music != "none" and plan.get("mode") != "montage":
        auds = ws.media(where="kind='audio' and status='ok'")
        mrow = None
        if music not in ("auto", "", None): mrow = ws.media(music)
        else:
            sp = {r["media_id"]: r["music_prob"] or 0 for r in ws.db.execute("select media_id, music_prob from audio")}
            musical = [a for a in auds if sp.get(a["id"], 0) >= 0.5]
            mrow = musical[0] if musical else None
        if mrow:
            import music as mus
            pay = next((c["s"] for c in cards if c.get("payoff")), None)
            bed = tmp / "bed.wav"; r = mus.fit(mrow["path"], dur, bed, pay); report["music"] = dict(file=mrow["name"], **r)
    # mix: voice (from the graded video) + sfx + ducked music
    ins = ["-i", str(video)]; fc = []; mix = ["[v0]"]
    fc.append("[0:a]aresample=48000,asplit=2[v0][vk]" if bed else "[0:a]aresample=48000[v0]")
    for k, e in enumerate(events):
        ins += ["-i", e["file"]]; d = int(round(e["at"] * 1000))
        fc.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={e['gain']}dB,adelay={d}|{d}[s{k}]"); mix.append(f"[s{k}]")
    if bed:
        ins += ["-i", str(bed)]; m = len(events) + 1
        fc.append(f"[{m}:a]aresample=48000,aformat=channel_layouts=stereo,volume=-15dB[mb];[mb][vk]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350[md]"); mix.append("[md]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.95[aout]")
    vchain = ("[0:v]" + ",".join(vf) + "[vout]") if vf else "[0:v]null[vout]"
    cmd = ["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join([vchain] + fc), "-map", "[vout]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "pcm_s24le", "-t", f"{dur:.3f}", str(out)]
    r = run(cmd)
    if r.returncode: raise RuntimeError(r.stderr[-1200:])
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True); ap.add_argument("--video", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--captions", default="keywords", choices=["keywords", "full", "none"]); ap.add_argument("--style", default="auto", help="auto|punch|luxe|clean or an aesthetic style id (e.g. inter_white, villa, editorial)")
    ap.add_argument("--sfx", default="on", choices=["on", "off"]); ap.add_argument("--music", default="auto"); ap.add_argument("--instruction", default="")
    a = ap.parse_args(); ws = Workspace(a.project)
    plan = json.loads((ws.root / "plans/edit_plan.json").read_text()); edl = json.loads((ws.root / "plans/edl.json").read_text())
    rep = finish(ws, a.video, a.out, plan, edl, a.captions, a.style, a.sfx, a.music, a.instruction)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
