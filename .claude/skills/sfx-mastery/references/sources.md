# Sources studied

The videos were watched by Gemini (the YouTube download route is blocked from the cloud IP). Most were watched by `gemini-flash-lite` because the larger models were overloaded. **The principles are cross-checked across sources; treat the exact mm:ss as approximate.**

## Videos the user sent (highest priority)
1. **Skymography: "How to Sound Design ANYTHING"** (`c0YINYT4Ozw`, 26:39)
   - Hierarchy: dialogue > music > SFX.
   - Fill lows, mids and highs.
   - Layer 3+ sounds; prefer emotional over literal sounds.
   - Pre-roll whooshes and risers 1–3 frames before the cut.
   - High-shelf cut on wind (≈09:56).
   - Clicks at 200% speed (12:26).
   - Pitch ±1–4 semitones on repeats (14:48).
   - Reverse an impact to make a riser.
   - An impact right on the cut (21:31).
2. **"Let's Talk Sound Design"** (`XBMEACTDsnY`, 31 min, cinematic)
   - Three categories: representational (on screen), additional (implied off screen), stylistic (whooshes, risers).
   - Layer 3–10 sounds; supporting layers at −5, −8 and −10 dB.
   - Pan to screen position.
   - Semitones −5…+5.
   - Reverb dry/wet to place a sound in a space; EQ for muffled or distant.
   - Crossfade audio cuts.
   - "Mute the music: the film should still feel finished."
3. **Clmzy: sound design masterclass** (`rwI5u8hMHqs`)
   - Five SFX classes: movement, texture, impact, atmosphere, time.
   - Fast whoosh: peak mid-move. Slow whoosh: starts 3–6 frames early.
   - A spacebar click on the first frame of a text pop.
   - Marker squeak for strokes; shutter for photos; cash printer for tallies.
   - Riser peaks 1 frame before impact. Hit for fast cuts, boom for reveals.
   - Ambience at −18 to −24 dB.
   - A 1 s dead-air pause before a pivot.
   - Score by emotion (7 categories); change music per section.
   - Stack 3–5 layers for compound transitions.

3b. **Jason Cooper: Claude Code + DaVinci Resolve automated editing** (`fSJh8etPngU`, 19 min)
   - Claude Code drives Resolve through the DaVinci Resolve MCP, makes motion graphics with **Hyperframes** (HTML + GSAP → MP4), rough cuts with WhisperX, and grades with a LUT at 75% key output.
   - HUD pop 0 → 1.05 → 1.0 in ~10 frames; titles 0.85 → 1.0 over 8–12 frames with a sub boom.
   - Whoosh 2 frames before the movement.
   - UI SFX −12 to −15 dB; music −22 to −26 dB, ducked 3–4 dB.
   - 12 fps stylised graphics.

## Tutorials
4. **Joseph (Video Editing): "Master Viral Sound Design for Short-Form Content"** (`HqPDRa7i97s`)
   - Three stages: motion (whooshes), texture (clicks, bells, highlighter, data), risers and hits.
   - **Whoosh peak = the peak motion-blur frame** (05:06–05:13).
   - Small whoosh under a big whoosh.
   - Clicks on pop-ups and rough cuts; bells on glows; risers then hits on payoffs (08:52–09:55).

5b. **Tim Runia: "The ONLY 3 Sound Effects You Need to Tell Any Story"** (`JOm_EqBoW0M`)
   - Whooshes (heavy, light, whip, wind), risers (rumble, cymbal, shockwave), impacts (deep, sharp), plus clicks.
   - Whoosh tail bleeds across the cut.
   - Impact transient on frame 1 of shot B.
   - Smash cut: riser, then music cut to silence.
   - Double riser: rumble under cymbal.
   - Whoosh into impact.
   - Clicks to pace montages.

## Measured (not watched)
5. **The reference reel ("J'arrête le hockey")** (see `reel-director/references/reference-breakdown.md`)
   - 38–56% of edits carry a hit.
   - An audio vacuum before the flash, then a shutter-and-boom hit.
   - Music used as an emotion fader.
6. **Epidemic Sound files, analysed with `sfx.py analyze`**
   - Whoosh peak 511 ms into the file; ka-ching 371 ms; low impact 243 ms; stamp 14 ms.
   - This is why anchors must be measured per file.

## Overnight study batch (folded in)
- **Gavin Herman: "How To Sound Design ANY Video In 15 Minutes"** (`9jBic4IDfxA`)
  - 3-pass system: vocals → SFX → music.
  - 5-plugin vocal chain.
  - SHAPE: Source, Hone, Amplify (low, mid, high layers), Place, Environment.
  - Music CFP: Choose, Fit, Polish. EQ-scoop 500 Hz–3 kHz under the voice; reversed downbeat as the riser into the next track; reverb tail out; submix.
- **Herman Huang: "3 Sound Design Secrets That Feel Like CHEATING"** (`tzfzkTAQsnE`, 1.1M): three-band whoosh layering, a de-esser pocket on the music, genre-matched packs, intentional mismatch, reverse-beat riser, reverb fade-out.
- **"How PRO Editors Sound Design $100K Broadcast Commercials"** (`IKEksVNckCo`): delete the music first; "what is the sound of the shot?"; ambience → dialogue/room tone → SFX → music.
- **Hormozi-style captions** (`O6-1Bd6SaXg`, 859K): see `viral-edit/references/caption-design.md`.
- **Retention editing** (`sLgHqZSe2o0`): captions ≤ 3 words, gaze continuity, stems for topic changes, strategic drops.
- **Short-form guides** (`R9Uu0JtvyMg` 756K, `dn9WHInXzGM` 605K, `MJHpo7pOaLg` 914K): 5-second hook, ≤ 19-character caption lines, cut the music on punchlines, white minimal layouts with shadows and grids, cubic easing on keyframes.
- **Finished-piece EDLs:**
  - Kvell Apparel (`OaVsCM0Zeio`, 574K): beat-locked hard cuts, foley only on visible actions, no graphic SFX.
  - LangEase (`SgmuplXU2iY`, 451K): every UI action sounded, kinetic type on the beat.
  - Iman-Gadzhi-style edit (`a4XpUhZ6si0`); street-clothing promos (`5i0vYvWcaGo`, `gbLmku5QACM`); SaaS explainer SFX (`7RA88Ds5dTQ`).
- **Motion:** Daniel Batal motion titles (`t_PPy3H1Q64`); Kristina, animation SFX basics (`rzOkHC5tZyA`); finzar transitions (`coeikLd0R84`, 1.4M).
- **Instagram reference** (Villa Surin "AI edits are trash… then Claude edited this"): basis of `viral-edit`.
- **HeyGen HyperFrames references** (motion.md, sound.md, captions.md, overlays.md): measured motion and sound craft from their launch films.

## Still pending
- Joseph's complete 2025 guide (`98CzEo5PIZ4`): the connection reset; retry.

