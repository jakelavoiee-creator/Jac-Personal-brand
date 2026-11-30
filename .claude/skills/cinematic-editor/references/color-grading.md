# Colour grading and colour storytelling

**Engine:** `scripts/color.py`:
- `analyze`: per-shot scope numbers, issues and skin hue
- `scopes`: waveform, RGB parade and vectorscope with the skin line
- `grade`: input transform → per-shot correction → look baked into a 33³ cube → finishing → concat → QC
- `qc`

**Looks:** `presets/color-presets.json` has 23 presets. Each lists emotion, use, contrast, exposure, WB, highlights, shadows, saturation, palette, skin, optional effects, footage requirements, and when not to use it.

**Never apply a LUT blindly.** Every look runs on top of a measured correction, and skin is protected.

## 1. Correction vs grading
- **Correction (technical, per shot):** make the image *true*.
  - Exposure and black/white points.
  - White balance from neutrals or skin.
  - Legal range (16–235 in 8-bit Rec.709).
  - Shot-to-shot match.
  - Done by `correction_params()`: WB from near-neutral pixels, exposure toward `skin_y` or `mid_y` (limited to ±1 stop), black and white points.
- **Grading (creative, per scene or film):** make the image *mean something*. Contrast shape, roll-off, palette, split tone, saturation by range, texture.
- **Order is fixed** (agreed by 6 of the tutorials studied):
  1. input transform
  2. correct
  3. contrast and saturation
  4. secondaries/skin
  5. look
  6. finishing (halation, bloom, grain, vignette)
  7. output

  Grading before correcting means every shot needs a different look.

## 2. Colour science you need
- **Rec.709 / sRGB display, gamma ≈ 2.4 (BT.1886).** Scene mid-grey (18% reflectance) sits around code 0.40–0.45 in a natural grade.
- **YCbCr vectorscope angles (Rec.709):**

  | Colour | Angle |
  |---|---|
  | magenta | 50° |
  | red | 103° |
  | **skin line** | **123°** |
  | orange | 138° |
  | yellow | 175° |
  | foliage | ≈205–210° |
  | green | 230° |
  | cyan/teal | 283° |
  | blue | 355° |

  Distance from centre = saturation.
- **Waveform:** vertical position = brightness. Faces typically sit at 0.45–0.65 (IRE 45–65), with darker skin lower; the creative intent decides.
- **RGB parade:** a neutral object means equal channels. A channel riding high in the highlights = a cast there.
- **HDR:** HLG and PQ sources (iPhone HDR = HLG + Dolby Vision 8.4) look washed out if treated as SDR. They are tone-mapped (zscale → hable) before measuring.
- **Log:** a flat, wide-gamut capture encoding. **Never stretch it with wheels.**
  - Apple Log is supported exactly: decode with Apple's published curve → BT.2020→709 matrix → filmic display curve. Verified: scene 18% grey lands at code 0.420 and neutrals stay neutral.
  - Other logs (S-Log3, V-Log, C-Log, LogC): use the vendor LUT or Resolve, then grade the result. Ingest flags them.
- **8-bit vs 10-bit:** 8-bit bands when pushed. Prefer curves to hard keys on 8-bit [UNzmPlaaOOc], and keep grade moves moderate.

## 3. The 15-step workflow (what the engine does, and what you decide)
1. **Know the target:** the brief's emotion → preset candidates (`presets/emotions.json`).
2. **Inspect the source:** profile (Rec.709 / HDR / log), bit depth, noise, white balance, skin present? (`color.py analyze`, ingest `log_guess`)
3. **Input transform:** `--input auto|rec709|hdr|apple_log`.
4. **Split into shots** (scene detection) so each gets its own correction.
5. **Set black and white points:** no clipping beyond intent (< 1.5% highlights, < 3% crushed).
6. **Exposure:** faces to `skin_y`, otherwise mid-grey to `mid_y`. Use global exposure, not lift/gamma/gain [Dnxz5R9HrVA].
7. **White balance:** from neutrals, or skin if there are no neutrals. Strength set per preset (`wb_strength`).
8. **Match shots** to a hero frame (`--match-ref t`) before any look.
9. **Check:** is the base natural? If the base is wrong, the look won't save it.
10. **Contrast shape:** S-curve around a pivot, soft roll-off knee; soften both ends, keep the middle strong.
11. **Saturation by range:** cut saturation in deep shadows and hot highlights (`sat_shadow_cut`, `sat_highlight_cut`) for density and to stop noise colouring.
12. **Palette:** split tone (`shadow_tint`/`mid_tint`/`highlight_tint`) and hue-band saturation (`hue_sat`). The skin band is protected (`skin_protect`).
13. **Skin pass:** a hue check against the 123° line and a chroma ceiling.
14. **Finishing, last:** halation, bloom, grain, vignette. Subtle (global blend ≈ 0.5 of what looks "good" in isolation [Wbs_b0zpk-Y]).
15. **QC:** clipping, crush, skin hue and saturation, overall saturation, shot match on exposure and WB, mobile readability (median luma ≥ 0.22 unless intentionally low-key). View on a phone at 50% brightness when possible.

## 4. Looks encyclopedia (A–K) → presets
| | Look | Feels like | Presets | Signature moves | Risks |
|---|---|---|---|---|---|
| A | Natural clean | honest, modern | clean_modern, personal_brand, documentary | neutral WB, mild contrast, skin true | looks "ungraded" if contrast is too soft |
| B | Luxury | refined, expensive | luxury_lifestyle, fashion, architecture | controlled highlights, rich blacks with detail, restrained saturation, clean skin, subtle vignette relight | over-saturating kills the premium feel |
| C | Teal & orange | blockbuster energy | teal_orange, automotive | skin toward 123–138°, shadows toward 283° | deeper skin turns muddy; teal in skin |
| D | Warm golden | nostalgia, love, hope | warm_cinematic, travel, emotional_storytelling | warm mids, soft highlights, halation | everything turns orange; protect whites |
| E | Cool moody | tension, isolation, tech | cool_cinematic, dark_cinematic | cool shadows, desaturated, low-key | faces go grey or blue: keep skin warm |
| F | Film print | cinematic texture | film_emulation, cinematic_storytelling | print-style roll-off, density from Sat-vs-Lum, grain, halation | print LUTs need Cineon input; here the curve is built in |
| G | Vintage / faded | memory, retro | vintage | lifted blacks (fade), warm/green tint, lower contrast | reads as a mistake on HD product shots |
| H | Bleach bypass | grit, war, sport | bleach_bypass | hard contrast, saturation 0.55, dense shadows | noise; ugly on beauty and food |
| I | Dreamy ethereal | romance, dreams | dreamy_ethereal | bloom, soft contrast, pastel highlights | mush on low-detail footage |
| J | Night / neon | nightlife, energy | nightlife, social_vibrant | saturated practicals, deep blacks, magenta/cyan accents | clipping neon; noise |
| K | Monochrome | timeless, serious | monochrome | WB before conversion, full tonal range, grain | flat light gives grey mush; never for colourway products |

Plus `motivational` and `product_commercial` (clean, vibrant separation, true product colour).

## 5. Colour psychology (context decides; no universal rules [consensus])
- Warm (orange, gold): comfort, nostalgia, intimacy, appetite.
- Cool (teal, blue): calm, isolation, technology, night, melancholy.
- Desaturation: seriousness, realism, grit, past. Saturation: youth, energy, joy, commerce.
- High contrast: drama, tension. Low contrast: softness, memory, dream.
- Green casts: unease or sickness (horror, *Matrix*). Avoid on skin unless intended.
- **One accent colour** in a muted palette directs the eye: brand colour, product, or the hero's jacket.
- Colour arcs carry story: cool → warm = hope or reconciliation; saturated → desaturated = loss.

## 6. Skin tones (most important element of a grade [CFwKvMZ309U])
- Good skin starts with white balance. Correct WB first, then judge skin.
- The vectorscope line (123°) is a lighthouse, not a prison. Natural skin of all complexions clusters near it; deeper skin has less luminance, not a different hue.
- Brightness varies by complexion and by intent. Don't push deep skin to 0.6 (it greys out), and don't pull fair skin to 0.4.
- Sample the forehead or cheek, not the lips or flushed areas.
- **When stylising (teal shadows, warm grade):** protect skin (`skin_protect` 0.6–0.9).
- **After hue shifts:** compensate saturation (Hue-vs-Sat with Hue-vs-Hue).
- **Don't** key skin hard on 8-bit footage; use soft hue-band masks (the engine's skin mask is soft).
- QC limits: skin hue within ±14° of the line; skin chroma < 0.19 (higher reads orange or magenta). Monochrome skips the hue check.

## 7. Shot matching
- **Order:** match **exposure** first, then **white balance**, then **contrast**, then **saturation**.
- **Hero shot:** pick it (the best-lit face) and match every other shot to it: `--match-ref <time>`.
- **Multi-camera** (iPhone + mirrorless): correct each camera's profile first (log vs Rec.709, HDR vs SDR). Matching across profiles without input transforms fails.
- **QC:**
  - median-luma spread across shots ≤ 0.05 (unless the lighting changes on purpose)
  - neutral-cast spread small
  - skin angle spread ≤ 6°

## 8. Advanced techniques (all in the finishing chain or the look)
- **Halation:** red-orange glow around highlights (film). 0.04–0.10; more reads as cheap.
- **Bloom:** soft highlight glow; dreamy and luxury looks. Keep it below where it veils faces.
- **Grain:** 0.15–0.35, applied last. Also hides banding and compression on phone footage.
- **Vignette:** 0.2–0.4, a "relight" that pulls the eye to the subject. Make it elliptical, never visible as a shape.
- **Film density:** lower saturation in bright saturated areas (Sat-vs-Lum, in moderation, or it blotches [pVbfxlPdTCk]).
- **Print emulation:** Kodak 2383-style roll-off and cool blacks, built into the curve. Real print LUTs need Cineon-log input [A2OLQNSIJgU].
- **Day-for-night:** −1.5 stops, cool WB, saturation 0.6, keep practicals bright.
- **Relighting with masks** (power windows): not automated here; use person-matte vignettes (`viral.py` matte) when a face needs lifting.

## 9. Colour storytelling
- Decide the palette *before* the grade: 1 dominant, 1 support and 1 accent colour (the brand accent for Aura).
- Keep a look consistent across a scene. Change it only on story beats: flashback = vintage/mono; turn = cool → warm.
- **Product honesty:** apparel colours (the Aura tees and hoodies) must stay true. Use `product_commercial`, or protect the product's hue band; never let a stylised grade change a colourway the customer will buy.

## 10. Colour QC checklist (automated by `color.py qc` and `qc.py`)
- clipping < 1.5%; crush < 3% (bleach and dark looks may hit ≈ 4% intentionally; note it)
- skin hue within ±14° and skin chroma < 0.19
- p95 chroma < 0.30 (garish above)
- shot match on exposure and WB
- mobile readability: median luma ≥ 0.22 unless low-key is intended
- Rec.709 tags on the export (or proper HLG tags for an HDR export)
- **Human pass:** does the colour express the brief's emotion? Is the product colour true?
