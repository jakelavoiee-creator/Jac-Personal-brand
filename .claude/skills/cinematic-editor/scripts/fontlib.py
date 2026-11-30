#!/usr/bin/env python3
"""fontlib.py: the caption/typography font library (open-licence Google Fonts, SIL OFL / Apache).

  python3 fontlib.py build      # download + make static weights named "<Family> <Weight>" + catalog.json
  python3 fontlib.py list

Every output font gets a unique family name ("Montserrat Black", "Playfair Display Italic") so libass/FFmpeg and
HyperFrames find exactly that weight on every OS. Licence files are kept next to the fonts.
"""
import io, json, re, sys, urllib.request, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "fonts" / "lib"
RAW = "https://raw.githubusercontent.com/google/fonts/main/"
W = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}

# (family, repo dir, files, weights wanted, category, use)
FONTS = [
 # impact / display (hooks, keyword punches, titles)
 ("Anton", "ofl/anton", ["Anton-Regular.ttf"], [400], "display", "tall condensed punch: hooks, numbers, MrBeast-style titles"),
 ("Bebas Neue", "ofl/bebasneue", ["BebasNeue-Regular.ttf"], [400], "display", "clean condensed caps: titles, lower thirds, sport/fashion"),
 ("Archivo Black", "ofl/archivoblack", ["ArchivoBlack-Regular.ttf"], [400], "display", "heavy grotesk: keyword captions, offers"),
 ("Oswald", "ofl/oswald", ["Oswald[wght].ttf"], [500, 700], "display", "condensed sans: news/doc style, stats"),
 ("League Gothic", "ofl/leaguegothic", ["LeagueGothic[wdth].ttf"], [400], "display", "very condensed: big stacked kinetic type"),
 ("Bangers", "ofl/bangers", ["Bangers-Regular.ttf"], [400], "display", "comic punch: playful/meme edits"),
 ("Staatliches", "ofl/staatliches", ["Staatliches-Regular.ttf"], [400], "display", "stencil-ish caps: streetwear, hype"),
 ("Teko", "ofl/teko", ["Teko[wght].ttf"], [600, 700], "display", "squared condensed: gaming, sport, tech"),
 ("Big Shoulders Display", "ofl/bigshouldersdisplay", ["BigShouldersDisplay[wght].ttf"], [800, 900], "display", "urban condensed: streetwear drops"),
 ("Barlow Condensed", "ofl/barlowcondensed", ["BarlowCondensed-Black.ttf", "BarlowCondensed-Bold.ttf"], [900, 700], "display", "condensed workhorse: stats, labels"),
 ("Righteous", "ofl/righteous", ["Righteous-Regular.ttf"], [400], "display", "retro rounded display: 70s/vintage"),
 ("Rubik", "ofl/rubik", ["Rubik[wght].ttf"], [700, 900], "display", "rounded heavy: friendly hooks, UI"),
 # caption sans (readable at speed)
 ("Montserrat", "ofl/montserrat", ["Montserrat[wght].ttf", "Montserrat-Italic[wght].ttf"], [500, 700, 800, 900], "sans", "the default viral caption font (Hormozi/podcast clips)"),
 ("Poppins", "ofl/poppins", ["Poppins-Medium.ttf", "Poppins-SemiBold.ttf", "Poppins-Bold.ttf", "Poppins-ExtraBold.ttf", "Poppins-Black.ttf"], [500, 600, 700, 800, 900], "sans", "geometric rounded captions: lifestyle, creators"),
 ("Inter", "ofl/inter", ["Inter[opsz,wght].ttf"], [400, 600, 800, 900], "sans", "neutral UI/minimal captions"),
 ("DM Sans", "ofl/dmsans", ["DMSans[opsz,wght].ttf"], [500, 700, 900], "sans", "soft geometric: clean modern brands"),
 ("Manrope", "ofl/manrope", ["Manrope[wght].ttf"], [600, 800], "sans", "premium tech/minimal"),
 ("Outfit", "ofl/outfit", ["Outfit[wght].ttf"], [500, 800], "sans", "modern geometric: lifestyle captions"),
 ("Plus Jakarta Sans", "ofl/plusjakartasans", ["PlusJakartaSans[wght].ttf"], [600, 800], "sans", "startup/brand captions"),
 ("Figtree", "ofl/figtree", ["Figtree[wght].ttf"], [600, 900], "sans", "friendly clean captions"),
 ("Lexend", "ofl/lexend", ["Lexend[wght].ttf"], [500, 800], "sans", "maximum readability (education, accessibility)"),
 ("Urbanist", "ofl/urbanist", ["Urbanist[wght].ttf"], [600, 900], "sans", "fashion/minimal"),
 ("Space Grotesk", "ofl/spacegrotesk", ["SpaceGrotesk[wght].ttf"], [500, 700], "sans", "tech, AI, futuristic"),
 ("Sora", "ofl/sora", ["Sora[wght].ttf"], [600, 800], "sans", "crypto/tech brands"),
 ("Syne", "ofl/syne", ["Syne[wght].ttf"], [700, 800], "sans", "art-gallery/editorial wide"),
 ("Work Sans", "ofl/worksans", ["WorkSans[wght].ttf"], [500, 800], "sans", "neutral doc subtitles"),
 ("Raleway", "ofl/raleway", ["Raleway[wght].ttf"], [500, 800], "sans", "elegant thin-to-heavy sans"),
 ("Nunito", "ofl/nunito", ["Nunito[wght].ttf"], [700, 900], "sans", "rounded friendly: kids, food, wholesome"),
 ("Kanit", "ofl/kanit", ["Kanit-Bold.ttf", "Kanit-Black.ttf", "Kanit-BlackItalic.ttf"], [700, 900, 901], "sans", "slanted sport/energy captions"),
 ("Open Sans", "ofl/opensans", ["OpenSans[wdth,wght].ttf"], [600, 800], "sans", "plain subtitles"),
 ("Archivo", "ofl/archivo", ["Archivo[wdth,wght].ttf"], [600, 900], "sans", "grotesk captions, editorial"),
 ("Bricolage Grotesque", "ofl/bricolagegrotesque", ["BricolageGrotesque[opsz,wdth,wght].ttf"], [600, 800], "sans", "trendy quirky grotesk (2024-25 creator look)"),
 # serif (luxury, editorial, emotional)
 ("Playfair Display", "ofl/playfairdisplay", ["PlayfairDisplay[wght].ttf", "PlayfairDisplay-Italic[wght].ttf"], [500, 800], "serif", "luxury/editorial headlines, italic accents"),
 ("DM Serif Display", "ofl/dmserifdisplay", ["DMSerifDisplay-Regular.ttf", "DMSerifDisplay-Italic.ttf"], [400, 401], "serif", "high-contrast luxury serif"),
 ("Instrument Serif", "ofl/instrumentserif", ["InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf"], [400, 401], "serif", "the 2024-25 'aesthetic' italic serif look"),
 ("Fraunces", "ofl/fraunces", ["Fraunces[SOFT,WONK,opsz,wght].ttf", "Fraunces-Italic[SOFT,WONK,opsz,wght].ttf"], [600, 900], "serif", "soft retro serif: warm brands"),
 ("Libre Baskerville", "ofl/librebaskerville", ["LibreBaskerville-Regular.ttf", "LibreBaskerville-Italic.ttf", "LibreBaskerville-Bold.ttf"], [400, 401, 700], "serif", "classic book serif: documentary, quotes"),
 ("Lora", "ofl/lora", ["Lora[wght].ttf", "Lora-Italic[wght].ttf"], [500, 700], "serif", "readable serif subtitles (emotional stories)"),
 ("Bodoni Moda", "ofl/bodonimoda", ["BodoniModa[opsz,wght].ttf", "BodoniModa-Italic[opsz,wght].ttf"], [500, 800], "serif", "fashion-magazine Didone"),
 ("Cinzel", "ofl/cinzel", ["Cinzel[wght].ttf"], [500, 800], "serif", "roman caps: epic, luxury titles"),
 ("Italiana", "ofl/italiana", ["Italiana-Regular.ttf"], [400], "serif", "thin fashion serif"),
 ("Prata", "ofl/prata", ["Prata-Regular.ttf"], [400], "serif", "elegant display serif"),
 # script / handwritten
 ("Caveat", "ofl/caveat", ["Caveat[wght].ttf"], [500, 700], "script", "handwritten notes, annotations"),
 ("Permanent Marker", "apache/permanentmarker", ["PermanentMarker-Regular.ttf"], [400], "script", "marker/street annotation"),
 ("Pacifico", "ofl/pacifico", ["Pacifico-Regular.ttf"], [400], "script", "retro surf script: playful titles"),
 ("Great Vibes", "ofl/greatvibes", ["GreatVibes-Regular.ttf"], [400], "script", "wedding/luxury calligraphy accents"),
 ("Satisfy", "ofl/satisfy", ["Satisfy-Regular.ttf"], [400], "script", "casual signature script"),
 ("Kalam", "ofl/kalam", ["Kalam-Bold.ttf"], [700], "script", "friendly handwriting"),
 # mono / tech
 ("Space Mono", "ofl/spacemono", ["SpaceMono-Bold.ttf"], [700], "mono", "terminal/tech captions, timestamps"),
 ("JetBrains Mono", "ofl/jetbrainsmono", ["JetBrainsMono[wght].ttf"], [700, 800], "mono", "code/AI topics"),
 ("IBM Plex Mono", "ofl/ibmplexmono", ["IBMPlexMono-Bold.ttf"], [700], "mono", "data/stat overlays"),
 # rounded / fun
 ("Fredoka", "ofl/fredoka", ["Fredoka[wdth,wght].ttf"], [600, 700], "rounded", "bubbly playful captions"),
 ("Baloo 2", "ofl/baloo2", ["Baloo2[wght].ttf"], [700, 800], "rounded", "chunky friendly captions"),
]


def fetch(path):
    url = RAW + urllib.parse.quote(path)
    with urllib.request.urlopen(url, timeout=60) as r: return r.read()


def rename(font, family):
    n = font["name"]
    for rec in list(n.names):
        if rec.nameID in (16, 17, 21, 22, 25): n.removeNames(nameID=rec.nameID)
    for pid, eid, lid in ((3, 1, 0x409), (1, 0, 0)):
        n.setName(family, 1, pid, eid, lid); n.setName("Regular", 2, pid, eid, lid)
        n.setName(family, 4, pid, eid, lid); n.setName(re.sub(r"\s+", "", family) + "-Regular", 6, pid, eid, lid)
    if "OS/2" in font: font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~0b1100001) | 0b1000000; font["OS/2"].usWeightClass = 400
    if "head" in font: font["head"].macStyle = 0
    return font


def build():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    OUT.mkdir(parents=True, exist_ok=True); cat, fails = [], []
    for fam, d, files, weights, kind, use in FONTS:
        try: lic = fetch(f"{d}/OFL.txt") if d.startswith("ofl") else fetch(f"{d}/LICENSE.txt")
        except Exception: lic = b""
        if lic: (OUT / f"{re.sub(r'\W', '', fam)}-LICENSE.txt").write_bytes(lic)
        made = []
        for f in files:
            try: data = fetch(f"{d}/{f}")
            except Exception as e: fails.append(f"{fam}: {f} ({e})"); continue
            italic = "Italic" in f
            if "[" in f:   # variable: cut static instances
                for w in weights:
                    if w % 100: continue
                    try:
                        ft = TTFont(io.BytesIO(data)); axes = {a.axisTag: (a.minValue, a.maxValue) for a in ft["fvar"].axes}
                        loc = {}
                        for tag, (lo, hi) in axes.items():
                            if tag == "wght": loc[tag] = max(lo, min(hi, w))
                            elif tag == "opsz": loc[tag] = hi if kind in ("display", "serif") else min(hi, max(lo, 24))
                            elif tag == "wdth": loc[tag] = min(hi, max(lo, 100))
                            else: loc[tag] = ft["fvar"].axes[[a.axisTag for a in ft["fvar"].axes].index(tag)].defaultValue
                        inst = instantiateVariableFont(ft, loc)
                        name = f"{fam} {W[w]}{' Italic' if italic else ''}"; rename(inst, name)
                        p = OUT / (re.sub(r"\W", "", name) + ".ttf"); inst.save(str(p)); made.append((name, p))
                    except Exception as e: fails.append(f"{fam} {w}: {e}")
            else:
                m = re.search(r"-(Thin|ExtraLight|Light|Regular|Medium|SemiBold|Bold|ExtraBold|Black)?(Italic)?\.ttf$", f)
                wn = (m.group(1) or "Regular") if m else "Regular"; it = bool(m and m.group(2)) or italic
                name = f"{fam}{'' if wn == 'Regular' else ' ' + wn}{' Italic' if it else ''}"
                ft = TTFont(io.BytesIO(data)); rename(ft, name); p = OUT / (re.sub(r"\W", "", name) + ".ttf"); ft.save(str(p)); made.append((name, p))
        for name, p in made:
            cat.append(dict(family=name, base=fam, file=f"lib/{p.name}", category=kind, use=use, licence="SIL OFL 1.1" if d.startswith("ofl") else "Apache 2.0"))
        print(f"{fam:24} {len(made)} file(s)")
    (OUT.parent / "catalog.json").write_text(json.dumps(dict(_about="Font library. Use the 'family' value as the font name (ASS Fontname / CSS font-family).", fonts=cat), indent=1))
    print(f"\n{len(cat)} font files from {len(FONTS)} families; failures: {fails if fails else 'none'}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "build": build()
    else:
        for f in json.loads((OUT.parent / "catalog.json").read_text())["fonts"]: print(f"{f['family']:34} {f['category']:8} {f['use']}")
