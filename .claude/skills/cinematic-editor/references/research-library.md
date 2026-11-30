# Research library and access log

**Honesty rules for this library:**
- **[verified]**: read on the primary source (platform help page, spec, standard).
- **[taught]**: stated in a tutorial that was watched through Gemini.
  - YouTube blocks direct download from this environment, so these were watched by Gemini, not by Claude frame by frame.
  - Most briefs fell back to `gemini-flash-lite` after 429 rate limits. Treat its timestamps and numbers as **approximate** until checked.
- **[consensus]**: several third-party sources agree.
- **[measured]**: produced by this skill's own tests.
- **[judgement]**: the editor's opinion, labelled as such.

Nothing here is claimed as a performance result. Where a source cites retention data, the source is named.

## Access log
| Batch | Videos | Watched how | Brief location (scratchpad at build time) |
|---|---|---|---|
| User's own references | c0YINYT4Ozw, XBMEACTDsnY, rwI5u8hMHqs, fSJh8etPngU, Short g5-_iPawguk, reel 98CzEo5PIZ4 | Gemini (`yt.py ask`) | learn/ |
| Instagram reference (Villa Surin "AI edits are trash…") | 1 reel | user-provided link, described via Gemini | viral-edit skill |
| Editing gaps | 4vLwhXY0ZRw, I66_LmOTlSk, J0ydlAqg6_8, O0qkkexHqZw, Wbs_b0zpk-Y, Xqy9L-88wcw, ZIa0s13_J8s, _Jznye0iqYE, dhpazqW_OaU, eyH-a964kAs, lVYQkejspR8, mKbRsediVEE, pVbfxlPdTCk, uGx4CzoHQpI | Gemini, mostly flash-lite | learn2/ |
| Colour grading | -9XX5KzeCp4, -k87m157X4I, 6wt7DxZt0hw, A2OLQNSIJgU, A_jzLUMBkgo, CFwKvMZ309U, Dnxz5R9HrVA, O6InkdLC1-g, SdRlm7xm6WI, UNzmPlaaOOc, fP2kn95pjQI, l3rOObH74TE, s5mr89YuiXk, xFms0GJp6P8 | Gemini flash-lite | learn_color/ |
| Web | Instagram/YouTube help pages, Netflix timed-text guide, WCAG 2.3.1, Emplifi Reels study, colourist articles (Boris FX skin line), safe-zone guides | web search + page reads | cited inline |

## What was learned, by topic (each item: source → rule)

### Story and retention
- **uGx4CzoHQpI [taught]**: sell the ending first: state the stakes, not the setup.
  - Structure: simple idea → stakes → escalation → twist → payoff.
  - Start audio immediately; zero filler.
  - Change a stimulus every few seconds, but *design* it rather than explain it.
- **O0qkkexHqZw [taught]**: the cut is a decision about what the viewer *doesn't* see.
  - Moving pauses changes perceived confidence.
  - Reaction cutaways amplify impact.
  - The Zeigarnik open loop keeps viewers "itching for the next frame".
  - The best edit is invisible.
- **Xqy9L-88wcw [taught]**: the 0.5 s context test: topic obvious to a scroller within half a second.
  - Hook text never in the bottom half of 9:16.
  - Don't name the payoff in the title.
  - Declutter the first frame.
  - Belief-challenging hooks.
  - Visually censor the payoff to create a curiosity gap.
- **dhpazqW_OaU [taught]**: audio blueprint first (VO + music + SFX locked before the picture).
  - Assembly edit before polish.
  - Vary the pace.
  - Land *actions* on beat accents rather than only cuts.
  - Glue two shots with one sound panned with the motion.
  - Kill your darlings.
- **J0ydlAqg6_8 [taught]**: flow, smash, jump, action, match cut.
  - Wide → Medium → Close for clarity.
  - Vary cutting speed to control emotional tempo.
- **Emplifi Reels study [consensus/third-party data]**: speech in the first 3 s correlated with higher 3-second retention (+11.7% in their dataset). Used as a heuristic in qc.py, not a promise.

### Sound
- **I66_LmOTlSk [taught]**: priority order is vocals > music > ambience > SFX.
  - Sound design can be emotional rather than literal.
  - Silence for contrast.
  - Reverb matched to the room size; EQ carving so each layer owns a band.
  - J/L cuts; never clip the master.
- **_Jznye0iqYE [taught]**: record about 1 minute of room tone at every location.
  - Foley = footsteps / cloth / props, recorded in separate passes.
  - *Feel* over strict sync.
  - Run a spotting session before cueing.
- **eyH-a964kAs [taught]**: J-cut = anticipation and urgency; L-cut = emotion that lingers.
  - **No** J/L cut = cold, mechanical or awkward on purpose.
  - J/L cuts carry the viewer into dreams and flashbacks.
- **lVYQkejspR8 [taught]**: speed ramps.
  - Ramp over 4–6 frames, ending 1 frame before terminal velocity.
  - Shoot at 60 fps and keep the camera speed constant on set.
  - Add motion blur in post.
  - **Always** pair with a whoosh or riser.
- Murch, *In the Blink of an Eye*: Rule of Six (emotion 51%, story 23%, rhythm 10%, eye-trace, 2D plane, 3D space), plus his "two and a half" layers rule. Chion: synchresis and added value. Orienting response and habituation. All in sound/README.

### Motion and typography
- **ZIa0s13_J8s [taught]**: texture on every graphic (too-clean reads as fake).
  - Don't cut *only* on beats: offsetting before or after uses predictive processing.
  - Fast-out/slow-in instead of default easy-ease.
  - Typographic hierarchy through weight and size contrast.
  - Stagger by hierarchy, never animate everything together.
  - Avoid overused tracks.
- **4vLwhXY0ZRw [taught]**: animate full phrases *by word*, not by character.
  - Range selector with ramp-up and high ease for silky reveals.
  - A null parent for secondary motion.
  - Speed graph, not default ease.
  - Always enable motion blur on fast moves.
  - Break up flat backgrounds (4-colour gradient, grid).
- **mKbRsediVEE [taught]**: proofread AI transcripts before styling.
  - Control words per block to control reading speed.
  - Keep transcription fps equal to the timeline's to avoid drift.
- **Netflix Timed Text Style Guide [verified]**: English adult reading speed up to 20 characters per second; minimum event duration 5/6 s.
- **WCAG 2.3.1 [verified]**: no more than 3 flashes in any one second.
- **HyperFrames motion/captions/sound/overlays rules** (installed skill docs).

### Colour
- **Order of operations** (Wbs_b0zpk-Y, -k87m157X4I, -9XX5KzeCp4, A2OLQNSIJgU, l3rOObH74TE, s5mr89YuiXk) [taught, consistent across 6 sources]:
  1. input transform (CST/log → working space)
  2. **correct** exposure and white balance
  3. contrast and saturation
  4. secondaries
  5. look/LUT on the **last** node(s)
  6. grain and halation at the very end
  7. output transform
- **Dnxz5R9HrVA [taught]**: exposure and contrast are about 80% of the grade and belong in node 1.
  - Use global exposure/offset rather than lift/gamma/gain for exposure.
  - Soften both ends; keep contrast in the middle.
  - If you keep pulling contrast back on every shot, the base look has too much.
- **pVbfxlPdTCk / A2OLQNSIJgU / O6InkdLC1-g [taught]**: film print LUTs (e.g. Kodak 2383) expect Cineon-log input.
  - Never stick one directly on log footage, and never "fix" it with key-output opacity.
  - Standard Cineon CSTs overshoot mid-grey (≈45 vs 35–40 expected).
  - Nudge warm prints toward green; use Sat-vs-Lum for density, in moderation.
- **CFwKvMZ309U / UNzmPlaaOOc / SdRlm7xm6WI [taught]**: skin.
  - Skin is the most important element of a grade, and good skin starts with white balance.
  - The vectorscope skin line (≈123°) is a lighthouse, not a prison.
  - Hue rotations need saturation compensation.
  - Never HSL-key 8-bit footage (banding); use curves or ColorSlice instead.
  - Anchor skin before split-toning.
  - Sample the forehead or cheek, not the lips.
  - Smoothing: medium texture first, small texture last.
- **6wt7DxZt0hw [taught]**: luxury = refinement over saturation.
  - Clean skin, controlled highlights, subtle relighting vignettes.
  - Lifestyle = soft organic realism; commercial pop = clean, vibrant separation.
- **-k87m157X4I [taught]**: saturate in HSV (channel 2), not with master saturation.
  - Soft spline roll-offs.
  - Creative LUT on the final node.
- **A_jzLUMBkgo [taught]**: correct to scopes, not to the monitor; fix channel imbalance in the RGB parade first.
- **s5mr89YuiXk [taught]**: Apple Log needs an iPhone 15 Pro or later.
  - Turn off FCP's auto camera LUT.
  - The LUT must match the log flavour.
  - Never stretch log with wheels alone.
- **Boris FX / colourist literature [consensus]**: skin line about 123° on a Rec.709 vectorscope; legal range 16–235.
  - iPhone HLG / Dolby Vision clips wash out without tone-mapping.

### Delivery (re-verify before relying on these)
- **Instagram Help [verified]**: aspect 1.91:1 to 9:16, ≥30 fps, ≥720 p.
- **YouTube Help [verified]**:
  - vertical or square videos up to 180 s are Shorts (since 15 Oct 2024)
  - 1080p SDR at 8 Mb/s (standard fps)
  - keep the recorded frame rate
- **TikTok [consensus]**: 1080×1920 H.264/AAC MP4, 30 fps. Third-party bitrate figures conflict.
- **Safe zones [consensus]**: no official spec. A central ≈900×1400 box; keep text above y≈1250 and off the right 11%.

## Known gaps
- Mixing for spatial/immersive formats: not covered.
- Real-device colour checks: not done. Grades are verified on scopes and in QC, not on a calibrated phone.
- Platform algorithm claims: deliberately excluded. They change and aren't verifiable.
