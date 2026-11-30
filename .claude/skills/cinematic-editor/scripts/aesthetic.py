#!/usr/bin/env python3
"""aesthetic.py: aesthetic, animated captions (editorial type, per-word / per-letter motion synced to speech).

Each word animates in at the moment it is spoken (blur -> sharp, fade, slight lift/rotation), phrases leave
softly. Typography mixes a clean sans with an italic serif (or handwritten) accent on the key word.
Rendered as ASS (libass via FFmpeg), so it runs on Windows/macOS/Linux with the library fonts.

  python3 aesthetic.py preview --video graded.mp4 --words words.json --out styles.mp4   # all styles on your clip
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FONTDIRS = [HERE.parent / "assets" / "fonts" / "lib", HERE.parent / "assets" / "fonts"]

CREAM, WHITE, GOLD, GREY = "F6F1E7", "FFFFFF", "E3C48A", "BFBFBF"

STYLES = {
 "inter_white": dict(name="Inter Black, big white", base="Inter Black", accent="Inter Black", size=0.075, accent_scale=1.0, case="upper",
                     color=WHITE, accent_color=WHITE, anim="word_fade", shadow=0, glow=False, group=3,
                     use="clean bold captions: big white Inter Black, no glow/shadow/outline; each word appears as spoken"),
 "editorial": dict(name="Editorial mix", base="Satoshi Medium", accent="Instrument Serif Italic", size=0.050, accent_scale=1.45, case="lower",
                   color=CREAM, accent_color=CREAM, anim="word_blur", shadow=0.6, glow=False, group=5,
                   use="the default aesthetic look: sans sentence, the key word in italic serif"),
 "villa": dict(name="Villa (lead line + giant serif word)", base="Satoshi Light", accent="Boska", size=0.034, accent_scale=4.2, case="upper_lead",
               color=WHITE, accent_color=WHITE, anim="villa", shadow=0.5, glow=False, group=6, spacing=6,
               use="hero moments: small spaced lead line, the key word huge in italic serif"),
 "glow": dict(name="Soft glow", base="DM Sans Medium", accent="DM Sans Medium", size=0.050, accent_scale=1.0, case="lower", color=WHITE, accent_color=WHITE,
              anim="word_rise", shadow=0, glow=True, group=5, use="night, music, dreamy: soft halo, words rise in"),
 "cinema": dict(name="Cinema spaced caps", base="Italiana", accent="Italiana", size=0.040, accent_scale=1.0, case="upper", color=CREAM, accent_color=CREAM,
                anim="letters_slow", shadow=0.5, glow=False, group=6, spacing=9, use="luxury, travel, slow films: letters appear one by one"),
 "sweep": dict(name="Reading sweep", base="Manrope SemiBold", accent="Manrope ExtraBold", size=0.048, accent_scale=1.0, case="lower", color=WHITE, accent_color=WHITE,
               anim="sweep", shadow=0.5, glow=False, group=6, use="talking/podcast but premium: the line waits in grey, words light up as spoken"),
 "serif_mix": dict(name="Serif sentence, sans accent", base="Playfair Display Medium Italic", accent="Montserrat ExtraBold", size=0.054, accent_scale=0.78, case="lower",
                   color=CREAM, accent_color=GOLD, anim="word_blur", shadow=0.6, glow=False, group=5, accent_upper=True, accent_spacing=3,
                   use="fashion/beauty voice-over: italic serif line, the key word in small bold caps"),
 "handnote": dict(name="Hand-written accent", base="Inter Regular", accent="Caveat Bold", size=0.046, accent_scale=1.7, case="lower", color=WHITE, accent_color=GOLD,
                  anim="word_blur_tilt", shadow=0.6, glow=False, group=5, use="personal, behind-the-scenes, founder story"),
 "letters": dict(name="Letter blur reveal", base="Outfit Medium", accent="Instrument Serif Italic", size=0.050, accent_scale=1.35, case="lower", color=WHITE, accent_color=CREAM,
                 anim="letters_blur", shadow=0.5, glow=False, group=4, use="tech-meets-aesthetic: each letter sharpens in"),
}


def bgr(h, a=0): return f"&H{a:02X}{h[4:6]}{h[2:4]}{h[0:2]}"


def ass_t(t):
    t = max(0.0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def merge_tokens(words):
    """Whisper splits 't-shirt' into 't' '-shirt': glue fragments back together."""
    out = []
    for w in words:
        t = w["w"].strip()
        if out and (t.startswith("-") or t.startswith("'")): out[-1] = dict(out[-1], w=out[-1]["w"] + t, e=w["e"])
        elif t: out.append(dict(w))
    return out


def clean(t): return re.sub(r"[^\w'’\-$%]", "", t)


def groups(words, n):
    """Phrases of <= n words, broken at pauses (> 0.3 s) and sentence ends; corrected brand phrases
    ('Aura Miami', 'Too Creative') are never split across two captions."""
    gs, cur = [], []
    for w in words:
        joined = cur and cur[-1].get("fixed") and w.get("fixed") and len(cur) < n + 2
        if cur and not joined and (len(cur) >= n or w["s"] - cur[-1]["e"] > 0.3 or re.search(r"[.?!]$", cur[-1]["w"])):
            gs.append(cur); cur = []
        cur.append(w)
    if cur: gs.append(cur)
    return gs


def key_index(g):
    import finish
    sc = [finish.word_score(w["w"], set(), w.get("fixed", False)) for w in g]
    i = max(range(len(g)), key=lambda k: (sc[k], len(clean(g[k]["w"]))))
    return i if sc[i] >= 1.0 else max(range(len(g)), key=lambda k: len(clean(g[k]["w"])))


def render(words, W, H, sid, t_end=None):
    st = STYLES[sid]; words = merge_tokens(words)
    size = int(H * st["size"] * (1.0 if H > W else 1.5)); acc = int(size * st["accent_scale"])
    y = int(H * (0.74 if H > W else 0.80)); x = W // 2
    sp = st.get("spacing", 0)
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         f"Style: A,{st['base']},{size},{bgr(st['color'])},{bgr(st['color'])},{bgr('000000', 255)},{bgr('000000', 150)},0,0,0,0,100,100,{sp},0,1,0,{st['shadow'] * size / 30:.1f},5,{int(W * .06)},{int(W * .06)},0,1",
         f"Style: G,{st['base']},{size},{bgr(st['color'], 255)},{bgr(st['color'], 255)},{bgr(st['color'], 170)},{bgr('000000', 255)},0,0,0,0,100,100,{sp},0,1,{size * 0.16:.1f},0,5,{int(W * .06)},{int(W * .06)},0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    gs = groups(words, st["group"])
    for gi, g in enumerate(gs):
        s = g[0]["s"] - 0.05; e = (gs[gi + 1][0]["s"] - 0.06) if gi + 1 < len(gs) else min(g[-1]["e"] + 0.8, t_end or 1e9)
        e = max(e, g[-1]["e"] + 0.25)
        if gi + 1 < len(gs): e = min(e, gs[gi + 1][0]["s"] - 0.06)   # never overlap the next phrase
        k = key_index(g); dur = int((e - s) * 1000)
        out_fade = f"\\fad(0,{60 if st['anim'] == 'word_fade' else min(220, dur // 4)})"
        if st["anim"] == "villa":
            lead = " ".join(clean(w["w"]).upper() for j, w in enumerate(g) if j != k)
            kw = clean(g[k]["w"]); k0 = int((g[k]["s"] - s) * 1000)
            L.append(f"Dialogue: 1,{ass_t(s)},{ass_t(e)},A,,0,0,0,,{{\\pos({x},{int(y - acc * 0.62)})\\alpha&HFF&\\t(0,260,\\alpha&H00&){out_fade}\\fsp{sp}}}{lead}")
            L.append(f"Dialogue: 1,{ass_t(s + k0 / 1000)},{ass_t(e)},A,,0,0,0,,{{\\pos({x},{int(y + acc * 0.12)})\\fn{st['accent']}\\fs{acc}\\fsp0\\alpha&HFF&\\blur14\\fscx112\\fscy112"
                     f"\\t(0,420,0.6,\\alpha&H00&\\blur0.8\\fscx100\\fscy100){out_fade}}}{kw}")
            continue
        parts = []
        for j, w in enumerate(g):
            off = max(0, int((w["s"] - s) * 1000)); txt = clean(w["w"])
            txt = txt.lower() if st["case"] == "lower" else txt.upper() if st["case"] == "upper" else txt
            is_k = j == k and st["accent"] != st["base"]
            fn = (f"\\fn{st['accent']}\\fs{acc}\\c{bgr(st['accent_color'])}" + (f"\\fsp{st.get('accent_spacing', 0)}" if st.get("accent_spacing") else "")) if is_k else ""
            if is_k and st.get("accent_upper"): txt = txt.upper()
            reset = (f"\\fn{st['base']}\\fs{size}\\c{bgr(st['color'])}\\fsp{sp}") if is_k else ""
            a = st["anim"]
            if a in ("word_blur", "word_blur_tilt"):
                tilt = "\\frz-4" if (is_k and a == "word_blur_tilt") else ""
                tag = f"{{{fn}{tilt}\\alpha&HFF&\\blur9\\t({off},{off + 300},0.5,\\alpha&H00&\\blur0.6)}}"
            elif a == "word_fade":   # clean: the word simply appears as it is spoken (80 ms fade, nothing else)
                tag = f"{{{fn}\\alpha&HFF&\\t({off},{off + 80},\\alpha&H00&)}}"
            elif a == "word_rise":
                tag = f"{{{fn}\\alpha&HFF&\\frx70\\blur6\\t({off},{off + 320},0.5,\\alpha&H00&\\frx0\\blur0.4)}}"
            elif a == "sweep":
                tag = f"{{{fn}\\alpha&HB4&\\t({off},{off + 180},\\alpha&H00&)}}"
            elif a in ("letters_slow", "letters_blur"):
                step = 45 if a == "letters_slow" else 22; ln = 420 if a == "letters_slow" else 260; bl = "\\blur3" if a == "letters_slow" else "\\blur10"
                txt = "".join(f"{{\\alpha&HFF&{bl}\\t({off + i * step},{off + i * step + ln},\\alpha&H00&\\blur0.5)}}{ch}" for i, ch in enumerate(txt))
                tag = "{" + fn + "}" if fn else ""
            else: tag = ""
            parts.append(tag + txt + ("{" + reset + "}" if reset else ""))
        body = " ".join(parts)
        L.append(f"Dialogue: 1,{ass_t(s)},{ass_t(e)},A,,0,0,0,,{{\\pos({x},{y}){out_fade}}}" + body)
        if st["glow"]:   # halo layer: only the (blurred) outline is visible; its alpha follows each word's reveal
            gb = body.replace("\\alpha&HFF&", "\\1a&HFF&\\3a&HFF&").replace("\\alpha&H00&", "\\3a&HB8&").replace("\\alpha&HB4&", "\\3a&HF0&")
            L.append(f"Dialogue: 0,{ass_t(s)},{ass_t(e)},G,,0,0,0,,{{\\pos({x},{y})\\blur16{out_fade}}}" + gb)
    return "\n".join(L) + "\n"


def burn(video, ass_text, out, start=None, dur=None, label=None):
    from medialib import ffpath
    a = Path(out).with_suffix(".ass"); a.write_text(ass_text, encoding="utf-8")
    vf = f"subtitles=filename='{ffpath(a)}':fontsdir='{ffpath(FONTDIRS[0])}'"
    vf = f"subtitles=filename='{ffpath(a)}':fontsdir='{ffpath(FONTDIRS[1])}'," + vf.replace("subtitles=", "subtitles=", 1) if False else vf
    if label: vf += f",drawtext=text='{label}':x=24:y=20:fontsize=22:fontcolor=white@0.85:box=1:boxcolor=black@0.4:boxborderw=8"
    cmd = ["ffmpeg", "-y", "-v", "error"] + (["-ss", f"{start:.2f}", "-t", f"{dur:.2f}"] if start is not None else []) + ["-i", str(video), "-vf", vf,
           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "aac", "-af", "aresample=48000", "-ar", "48000", str(out)]
    subprocess.run(cmd, check=True)


def preview(video, words, out, windows):
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(video)], capture_output=True, text=True).stdout)
    W, H = info["streams"][0]["width"], info["streams"][0]["height"]
    parts = []; tmp = Path(out).parent / "aes_parts"; tmp.mkdir(exist_ok=True)
    for i, sid in enumerate(STYLES):
        a, b = windows[i % len(windows)]
        ws = [dict(w, s=w["s"] - a, e=w["e"] - a) for w in words if a <= w["s"] < b - 0.3]
        p = tmp / f"{i}_{sid}.mp4"
        burn(video, render(ws, W, H, sid, t_end=b - a), p, start=a, dur=b - a, label=f"{i + 1}  {STYLES[sid]['name']}")
        parts.append(p)
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    return parts


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preview", "list"]); ap.add_argument("--video"); ap.add_argument("--words"); ap.add_argument("--out", default="aesthetic_styles.mp4")
    a = ap.parse_args()
    if a.cmd == "list":
        for k, v in STYLES.items(): print(f"{k:11} {v['name']:38} {v['use']}")
    else:
        W_ = json.loads(Path(a.words).read_text()); W_ = W_.get("words", W_) if isinstance(W_, dict) else W_
        wins = [(6.0, 10.6), (10.6, 15.2), (15.2, 19.8), (19.8, 24.2), (24.2, 28.4), (28.4, 33.0), (6.0, 10.6), (10.6, 15.2)]
        preview(a.video, W_, a.out, wins); print(a.out)
