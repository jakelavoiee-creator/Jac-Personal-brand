#!/usr/bin/env python3
"""captionlib.py: the caption style library (44 styles) and the renderer that turns words into animated captions.

Rendering is ASS subtitles burned by FFmpeg/libass, so it runs anywhere FFmpeg runs (Windows included) with the
library fonts (assets/fonts/lib). Every style says what it is FOR and when NOT to use it.

  python3 captionlib.py list
  python3 captionlib.py preview STYLE_ID [--out preview.mp4]     # 4-second sample on a grey frame

MODES  keyword = only the words that carry the message, one card at a time
       phrase  = 2-4 word groups, the whole group visible, active word highlighted as it is spoken
       word    = one word at a time (fast, high-energy)
       line    = classic subtitles, 1-2 lines (docs, interviews, accessibility)
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "assets" / "fonts" / "lib"

# colours are RRGGBB; alpha 0..255 (0 = opaque)
WHITE, BLACK, YELLOW, GREEN, RED, GOLD, CYAN, PINK, ORANGE = "FFFFFF", "000000", "FFE600", "39FF14", "FF2D2D", "D9B36C", "00E5FF", "FF4FD8", "FF8A00"


def S(id, name, font, size, case, color, mode, anim, hl, hl_color=None, outline=0, outline_color=BLACK, shadow=0, shadow_alpha=110, box=None,
      spacing=0, y=0.70, max_words=3, use="", avoid="", emotions=(), accent=None):
    return dict(id=id, name=name, font=font, size=size, case=case, color=color, mode=mode, anim=anim, highlight=hl, hl_color=hl_color or accent or YELLOW,
                outline=outline, outline_color=outline_color, shadow=shadow, shadow_alpha=shadow_alpha, box=box, spacing=spacing, y=y, max_words=max_words,
                use=use, avoid=avoid, emotions=list(emotions))


STYLES = [
 # --- bold punch (education, offers, motivation)
 S("punch_yellow", "Punch: white caps, yellow active word", "Montserrat Black", 0.064, "upper", WHITE, "phrase", "pop", "color", YELLOW, outline=5, shadow=2,
   use="podcast/education clips, offers, hooks (the most common viral talking-head style)", avoid="luxury, grief", emotions=("confidence", "urgency", "authority", "motivation")),
 S("punch_green", "Punch: green highlight", "Montserrat Black", 0.064, "upper", WHITE, "phrase", "pop", "color", GREEN, outline=5, shadow=2,
   use="money/growth/finance topics", avoid="luxury", emotions=("confidence", "urgency")),
 S("punch_box", "Punch: active word in a colour box", "Montserrat ExtraBold", 0.060, "upper", WHITE, "phrase", "pop", "box", "7B2FFF", outline=4,
   use="high-energy creator captions, active word boxed", avoid="slow/emotional", emotions=("playfulness", "urgency", "joy")),
 S("word_pop", "Single word pop", "Montserrat Black", 0.090, "upper", WHITE, "word", "pop", "none", outline=6, shadow=3,
   use="fast hype edits, one word per beat", avoid="anything over ~3 words/s of reading; calm pieces", emotions=("urgency", "motivation", "anger")),
 S("anton_stack", "Anton condensed punch", "Anton", 0.085, "upper", WHITE, "phrase", "bounce", "color", YELLOW, outline=4, shadow=3, max_words=2,
   use="MrBeast-style big condensed words, hooks", avoid="long sentences", emotions=("surprise", "urgency", "joy")),
 S("bebas_clean", "Bebas clean caps", "Bebas Neue", 0.080, "upper", WHITE, "phrase", "slide_up", "color", GOLD, shadow=2, max_words=3,
   use="sport, fashion, streetwear statements", avoid="small sizes (thin strokes)", emotions=("confidence", "pride", "desire")),
 S("archivo_keyword", "Archivo keyword cards", "Archivo Black", 0.070, "upper", WHITE, "keyword", "pop", "accent", GOLD, outline=3, shadow=3,
   use="keyword-only captions for offers (Aura default)", avoid="full transcripts", emotions=("confidence", "pride", "urgency"), accent=GOLD),
 S("kanit_italic", "Kanit slanted energy", "Kanit Black Italic", 0.066, "upper", WHITE, "phrase", "slide_right", "color", ORANGE, outline=4, shadow=2,
   use="sport/fitness/car energy", avoid="luxury, calm", emotions=("motivation", "urgency")),
 S("bangers_comic", "Comic punch", "Bangers", 0.080, "upper", YELLOW, "word", "bounce", "none", outline=6, shadow=4,
   use="memes, comedy, gaming", avoid="anything premium or serious", emotions=("playfulness", "humor")),
 S("rubik_rounded", "Rounded friendly", "Rubik Black", 0.062, "sentence", WHITE, "phrase", "pop", "color", CYAN, outline=4, shadow=2,
   use="friendly tutorials, lifestyle", avoid="serious docs", emotions=("joy", "trust", "playfulness")),
 S("poppins_soft", "Poppins soft creator", "Poppins ExtraBold", 0.058, "sentence", WHITE, "phrase", "fade_up", "color", PINK, outline=3, shadow=2,
   use="lifestyle/beauty creators", avoid="hard-sell", emotions=("joy", "intimacy", "calm")),
 S("teko_tech", "Teko tech", "Teko Bold", 0.080, "upper", WHITE, "phrase", "glitch_in", "color", CYAN, shadow=2,
   use="gaming, tech, AI", avoid="luxury, emotional", emotions=("urgency", "curiosity")),
 S("bigshoulders_street", "Streetwear condensed", "Big Shoulders Display Black", 0.085, "upper", WHITE, "keyword", "drop", "accent", RED, shadow=3,
   use="streetwear drops, hype product launches", avoid="soft/emotional", emotions=("confidence", "desire", "pride"), accent=RED),
 S("staatliches_drop", "Stencil drop", "Staatliches", 0.082, "upper", WHITE, "keyword", "drop", "accent", YELLOW, shadow=3,
   use="hype announcements, sales", avoid="emotional stories", emotions=("urgency", "pride")),
 S("barlow_stats", "Condensed stats", "Barlow Condensed Black", 0.075, "upper", WHITE, "keyword", "count_pop", "accent", GREEN, shadow=2,
   use="numbers, prices, data callouts", avoid="no numbers in the line", emotions=("authority", "confidence")),
 # --- karaoke / active word
 S("karaoke_fill", "Karaoke fill", "Poppins Black", 0.060, "upper", "8A8A8A", "phrase", "fade", "karaoke", WHITE, outline=3, max_words=4,
   use="storytime, podcasts: the eye follows the voice", avoid="emotional confessions (feels gamified)", emotions=("curiosity", "humor", "joy")),
 S("highlight_marker", "Marker highlight", "Inter Black", 0.056, "sentence", BLACK, "phrase", "fade", "marker", YELLOW, max_words=4,
   use="education: key word marked like a highlighter", avoid="dark busy backgrounds without a plate", emotions=("authority", "curiosity", "trust")),
 S("underline_reveal", "Underline reveal", "Manrope ExtraBold", 0.054, "sentence", WHITE, "phrase", "fade_up", "underline", GOLD, shadow=2,
   use="premium education, business", avoid="hype", emotions=("authority", "trust", "confidence")),
 # --- luxury / editorial
 S("luxe_serif", "Luxe italic serif", "Playfair Display Medium Italic", 0.070, "sentence", "F4EDE1", "keyword", "rise_blur", "none", shadow=2, shadow_alpha=150,
   use="luxury, fashion, premium product, Aura brand films", avoid="fast tutorials", emotions=("luxury", "desire", "calm", "awe")),
 S("instrument_aesthetic", "Aesthetic serif (Instrument)", "Instrument Serif Italic", 0.074, "sentence", WHITE, "phrase", "rise_blur", "none", shadow=1, max_words=4,
   use="2024-25 aesthetic edits, travel, lifestyle", avoid="hard-sell offers", emotions=("nostalgia", "calm", "intimacy", "hope")),
 S("dmserif_contrast", "High-contrast serif", "DM Serif Display", 0.068, "title", WHITE, "keyword", "fade_up", "none", shadow=2,
   use="editorial titles, quotes", avoid="small sizes", emotions=("authority", "luxury")),
 S("bodoni_fashion", "Fashion Didone", "Bodoni Moda Medium Italic", 0.070, "sentence", WHITE, "keyword", "rise_blur", "none", shadow=1,
   use="fashion, beauty, perfume", avoid="tech/gaming", emotions=("desire", "luxury")),
 S("cinzel_epic", "Roman caps (epic)", "Cinzel ExtraBold", 0.060, "upper", "EADBB8", "keyword", "slow_fade", "none", shadow=2, spacing=6,
   use="epic/cinematic titles, history, luxury watches", avoid="casual vlogs", emotions=("awe", "pride", "luxury")),
 S("italiana_thin", "Thin fashion serif", "Italiana", 0.068, "upper", WHITE, "keyword", "slow_fade", "none", spacing=10,
   use="minimal luxury, perfume, jewellery", avoid="busy footage (too thin)", emotions=("luxury", "calm")),
 S("fraunces_warm", "Warm retro serif", "Fraunces Black", 0.064, "sentence", "FFF3DC", "phrase", "fade_up", "color", ORANGE, shadow=2,
   use="food, cafe, warm brands", avoid="tech", emotions=("joy", "nostalgia")),
 # --- minimal / clean / doc
 S("clean_sub", "Clean subtitle", "Inter SemiBold", 0.040, "sentence", WHITE, "line", "fade", "none", box=dict(color=BLACK, alpha=110),
   use="interviews, docs, accessibility-first", avoid="hype", emotions=("trust", "sadness", "loneliness", "authority")),
 S("minimal_lower", "Minimal lowercase", "DM Sans Medium", 0.046, "lower", WHITE, "phrase", "fade", "none", shadow=1, max_words=4,
   use="calm aesthetic vlogs", avoid="offers", emotions=("calm", "intimacy", "nostalgia")),
 S("netflix_style", "Film subtitle", "Lexend Medium", 0.038, "sentence", WHITE, "line", "cut", "none", outline=2,
   use="documentary/cinematic stories, foreign language", avoid="short punchy reels", emotions=("trust", "sadness", "suspense")),
 S("serif_subtitle", "Serif subtitle", "Lora Medium", 0.042, "sentence", "F2F2F2", "line", "fade", "none", shadow=2,
   use="emotional stories, poetry, voice-over", avoid="fast edits", emotions=("sadness", "hope", "intimacy", "nostalgia")),
 S("grotesk_editorial", "Editorial grotesk", "Bricolage Grotesque ExtraBold", 0.058, "sentence", WHITE, "phrase", "fade_up", "color", GOLD, shadow=1,
   use="2024-25 editorial creators, design topics", avoid="", emotions=("curiosity", "confidence")),
 S("syne_wide", "Wide art-gallery", "Syne ExtraBold", 0.052, "upper", WHITE, "keyword", "fade", "none", spacing=4,
   use="art, architecture, design", avoid="long text", emotions=("awe", "calm", "luxury")),
 S("space_mono", "Terminal mono", "Space Mono Bold", 0.044, "lower", "B6FF9E", "word", "typewriter", "none", box=dict(color=BLACK, alpha=60),
   use="tech, AI, coding, hacker vibe", avoid="luxury, emotional", emotions=("curiosity", "tension")),
 # --- playful / social
 S("bubble_fredoka", "Bubble rounded", "Fredoka Bold", 0.066, "sentence", WHITE, "phrase", "bounce", "color", PINK, outline=5, shadow=2,
   use="kids, food, wholesome, pets", avoid="serious", emotions=("joy", "playfulness")),
 S("baloo_chunky", "Chunky friendly", "Baloo 2 ExtraBold", 0.064, "sentence", YELLOW, "phrase", "bounce", "color", WHITE, outline=5,
   use="family/fun content", avoid="premium", emotions=("joy", "playfulness")),
 S("marker_note", "Marker annotation", "Permanent Marker", 0.060, "sentence", WHITE, "keyword", "pop", "none", shadow=2,
   use="hand-made annotations, BTS", avoid="luxury", emotions=("playfulness", "intimacy", "humor")),
 S("caveat_note", "Handwritten note", "Caveat Bold", 0.066, "sentence", WHITE, "phrase", "fade_up", "none", shadow=2, max_words=4,
   use="personal diary, journaling", avoid="hard-sell", emotions=("intimacy", "nostalgia", "hope")),
 S("pacifico_retro", "Retro script", "Pacifico", 0.064, "title", WHITE, "keyword", "bounce", "none", shadow=3,
   use="summer, beach, retro", avoid="serious", emotions=("joy", "nostalgia")),
 # --- high-contrast plates and gradients
 S("plate_black", "Black plate caps", "Archivo Black", 0.054, "upper", WHITE, "phrase", "pop", "color", YELLOW, box=dict(color=BLACK, alpha=40),
   use="busy/bright backgrounds where outlines fail", avoid="", emotions=("authority", "urgency", "confidence")),
 S("plate_white", "White plate, black text", "Montserrat Black", 0.052, "upper", BLACK, "phrase", "pop", "none", box=dict(color=WHITE, alpha=0),
   use="TikTok native-text look, bright outdoor footage", avoid="dark moody grades", emotions=("joy", "curiosity", "humor")),
 S("neon_glow", "Neon glow", "Outfit ExtraBold", 0.064, "upper", PINK, "phrase", "glow", "color", CYAN, outline=2, outline_color=PINK, shadow=0,
   use="nightlife, music, party", avoid="daylight, corporate", emotions=("desire", "joy", "playfulness")),
 S("outline_only", "Outline only", "Montserrat Black", 0.080, "upper", "000000", "keyword", "zoom_out", "none", outline=4, outline_color=WHITE,
   use="bold statement over clean backgrounds", avoid="busy backgrounds", emotions=("confidence", "pride")),
 S("shadow_soft", "Soft shadow sentence", "Plus Jakarta Sans ExtraBold", 0.050, "sentence", WHITE, "phrase", "fade_up", "color", GOLD, shadow=3, shadow_alpha=80, max_words=4,
   use="brand/startup voice-overs", avoid="", emotions=("trust", "confidence", "hope")),
 S("oswald_news", "News lower caps", "Oswald Bold", 0.056, "upper", WHITE, "line", "slide_up", "none", box=dict(color="C8102E", alpha=0),
   use="news-style facts, breaking", avoid="lifestyle", emotions=("urgency", "authority")),
 S("urbanist_fashion", "Urbanist fashion", "Urbanist Black", 0.060, "upper", WHITE, "keyword", "slide_up", "none", spacing=3, shadow=1,
   use="fashion lookbooks, minimal streetwear", avoid="", emotions=("desire", "confidence", "luxury")),
 S("lexend_readable", "Max readability", "Lexend ExtraBold", 0.056, "sentence", WHITE, "phrase", "fade", "color", YELLOW, outline=4,
   use="education, accessibility, older audiences", avoid="", emotions=("trust", "authority")),
]
BY_ID = {s["id"]: s for s in STYLES}
EMO_DEFAULT = {"luxury": "luxe_serif", "desire": "bodoni_fashion", "calm": "minimal_lower", "awe": "cinzel_epic", "sadness": "serif_subtitle", "loneliness": "clean_sub",
               "nostalgia": "instrument_aesthetic", "intimacy": "caveat_note", "hope": "serif_subtitle", "trust": "clean_sub", "authority": "underline_reveal",
               "confidence": "punch_yellow", "urgency": "word_pop", "motivation": "anton_stack", "playfulness": "bubble_fredoka", "humor": "plate_white",
               "joy": "rubik_rounded", "curiosity": "karaoke_fill", "surprise": "anton_stack", "pride": "bebas_clean", "suspense": "netflix_style",
               "tension": "netflix_style", "fear": "netflix_style", "anger": "word_pop", "inspiration": "anton_stack"}


def bgr(hexrgb, alpha=0): return f"&H{alpha:02X}{hexrgb[4:6]}{hexrgb[2:4]}{hexrgb[0:2]}"


def ass_t(t):
    t = max(0.0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def casefix(t, case):
    return t.upper() if case == "upper" else t.lower() if case == "lower" else t.title() if case == "title" else t


def anim_tags(a, x, y, H, dur_ms=None, big=108):
    m = int(H * 0.018)
    return {
        "pop": f"\\pos({x},{y})\\fad(30,90)\\fscx62\\fscy62\\t(0,110,\\fscx{big}\\fscy{big})\\t(110,200,\\fscx100\\fscy100)",
        "bounce": f"\\pos({x},{y})\\fad(20,90)\\fscx40\\fscy40\\t(0,120,\\fscx118\\fscy118)\\t(120,190,\\fscx94\\fscy94)\\t(190,260,\\fscx100\\fscy100)",
        "slide_up": f"\\move({x},{y + m * 2},{x},{y},0,220)\\fad(80,100)",
        "slide_right": f"\\move({x - m * 4},{y},{x},{y},0,200)\\fad(60,90)",
        "fade_up": f"\\move({x},{y + m},{x},{y},0,300)\\fad(160,140)",
        "fade": f"\\pos({x},{y})\\fad(120,120)",
        "slow_fade": f"\\pos({x},{y})\\fad(450,350)",
        "rise_blur": f"\\move({x},{y + m},{x},{y},0,380)\\fad(240,240)\\blur6\\t(0,320,\\blur0.6)",
        "drop": f"\\move({x},{y - m * 3},{x},{y},0,160)\\fad(10,90)\\fscy120\\t(160,240,\\fscy100)",
        "zoom_out": f"\\pos({x},{y})\\fad(20,100)\\fscx160\\fscy160\\t(0,180,\\fscx100\\fscy100)",
        "glitch_in": f"\\pos({x},{y})\\fad(0,80)\\fscx120\\t(0,40,\\fscx96)\\t(40,80,\\fscx104)\\t(80,120,\\fscx100)",
        "glow": f"\\pos({x},{y})\\fad(80,120)\\blur8\\t(0,200,\\blur2)",
        "count_pop": f"\\pos({x},{y})\\fad(20,90)\\fscx70\\fscy70\\t(0,140,\\fscx115\\fscy115)\\t(140,220,\\fscx100\\fscy100)",
        "typewriter": f"\\pos({x},{y})",
        "cut": f"\\pos({x},{y})",
    }.get(a, f"\\pos({x},{y})\\fad(60,90)")


def render_ass(events, W, H, style, words=None):
    """events: list of dict(s, e, text, words=[{s,e,w}], emphasis=bool, payoff=bool). Returns ASS text."""
    st = style; vertical = H > W
    size = int(H * st["size"] * (1.0 if vertical else 1.45))
    if st["mode"] == "line": size = int(H * st["size"] * (1.0 if vertical else 1.25))
    y = int(H * (st["y"] if vertical else min(0.86, st["y"] + 0.1)))
    box = st.get("box"); bs = 3 if box else 1
    back = bgr(box["color"], box["alpha"]) if box else bgr(BLACK, st["shadow_alpha"])
    outline = (size * 0.18 if box else st["outline"] * size / 90) if (box or st["outline"]) else 0
    hl = bgr(st["hl_color"]); base = bgr(st["color"])
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         f"Style: C,{st['font']},{size},{base},{bgr(st['hl_color'])},{bgr(box['color'], box['alpha']) if box else bgr(st['outline_color'])},{back},0,0,0,0,100,100,{st['spacing']},0,{bs},{outline:.1f},{st['shadow'] * size / 90:.1f},5,{int(W * 0.07)},{int(W * 0.07)},0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    x = W // 2
    for ev in events:
        txt_words = [casefix(w["w"] if isinstance(w, dict) else w, st["case"]) for w in (ev.get("words") or [{"w": t} for t in ev["text"].split()])]
        big = 118 if ev.get("payoff") else 108
        tags = anim_tags(st["anim"], x, y, H, big=big)
        if st["mode"] == "phrase" and st["highlight"] in ("color", "box", "karaoke", "marker", "underline") and ev.get("words"):
            # one event per spoken word: the group stays, the active word is highlighted (eye follows the voice)
            ws_ = ev["words"]
            for k, w in enumerate(ws_):
                s = ev["s"] if k == 0 else w["s"]; e = ws_[k + 1]["s"] if k + 1 < len(ws_) else ev["e"]
                parts = []
                for j, t in enumerate(txt_words):
                    if st["highlight"] == "karaoke":
                        parts.append(("{\\c" + hl + "&}" if j <= k else "{\\c" + base + "&}") + t)
                    elif j == k:
                        if st["highlight"] == "color": parts.append("{\\c" + hl + "&\\fscx108\\fscy108}" + t + "{\\c" + base + "&\\fscx100\\fscy100}")
                        elif st["highlight"] == "box": parts.append("{\\3c" + hl + "&\\bord" + f"{size * 0.22:.0f}" + "}" + t + "{\\3c" + bgr(st["outline_color"]) + f"&\\bord{outline:.1f}" + "}")
                        elif st["highlight"] == "marker": parts.append("{\\3c" + hl + "&\\bord" + f"{size * 0.16:.0f}" + "}" + t + "{\\bord0}")
                        elif st["highlight"] == "underline": parts.append("{\\u1\\c" + hl + "&}" + t + "{\\u0\\c" + base + "&}")
                    else: parts.append(t)
                head = tags if k == 0 else f"\\pos({x},{y})"
                L.append(f"Dialogue: 0,{ass_t(s)},{ass_t(e)},C,,0,0,0,,{{{head}}}" + " ".join(parts))
            continue
        text = " ".join(txt_words)
        if st["highlight"] in ("accent",) and (ev.get("emphasis") or ev.get("payoff")): text = "{\\c" + hl + "&}" + text
        elif st["highlight"] == "color" and ev.get("emphasis") and st["mode"] != "phrase": text = "{\\c" + hl + "&}" + text
        if st["anim"] == "typewriter":   # reveal letter by letter with karaoke timing
            n = max(1, len(text)); cs = max(1, int((min(ev["e"] - ev["s"], 0.6) * 100) / n))
            text = "".join("{\\k" + str(cs) + "}" + ch for ch in text)
            tags += "\\1a&HFF&\\2a&H00&" if False else ""
        L.append(f"Dialogue: 0,{ass_t(ev['s'])},{ass_t(ev['e'])},C,,0,0,0,,{{{tags}}}{text}")
    return "\n".join(L) + "\n"


def preview(sid, out):
    st = BY_ID[sid]; W, H = 1080, 1920
    words = [dict(s=0.3 + 0.32 * i, e=0.3 + 0.32 * i + 0.28, w=w) for i, w in enumerate("buy one get one free today".split())]
    if st["mode"] == "word": evs = [dict(s=w["s"], e=w["e"] + 0.04, text=w["w"], words=[w]) for w in words]
    elif st["mode"] == "keyword": evs = [dict(s=0.3, e=1.4, text="One of None", emphasis=False), dict(s=1.5, e=3.2, text="get one free", payoff=True, emphasis=True)]
    elif st["mode"] == "line": evs = [dict(s=0.3, e=3.2, text="Buy one, get one free today.")]
    else: evs = [dict(s=words[0]["s"], e=words[2]["e"], text="buy one get", words=words[:3]), dict(s=words[3]["s"], e=3.4, text="one free today", words=words[3:])]
    ass = Path(out).with_suffix(".ass"); ass.write_text(render_ass(evs, W, H, st), encoding="utf-8")
    from medialib import ffpath
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x3a3f47:s=1080x1920:d=3.6:r=30", "-vf",
                    f"subtitles=filename='{ffpath(ass)}':fontsdir='{ffpath(FONTS)}'", "-pix_fmt", "yuv420p", str(out)], check=True)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "preview", "json"]); ap.add_argument("style", nargs="?"); ap.add_argument("--out", default="caption_preview.mp4")
    a = ap.parse_args()
    if a.cmd == "list":
        for s in STYLES: print(f"{s['id']:22} {s['mode']:8} {s['font']:32} {s['anim']:10} {s['highlight']:9} | {s['use']}")
    elif a.cmd == "json":
        (HERE.parent / "presets/caption-styles.json").write_text(json.dumps(dict(styles=STYLES, emotion_default=EMO_DEFAULT), indent=1)); print(len(STYLES), "styles")
    else: preview(a.style, a.out); print(a.out)
