# Editing intelligence: the 24 systems and where each one lives

Status key:
- **built**: working code, tested
- **guided**: a written procedure Claude follows (judgement can't be automated honestly)
- **partial**: some of it is automated; the rest is guided

| # | System | Status | Where |
|---|---|---|---|
| 1 | Creative-director brief + emotional decision engine | built + guided | `templates/creative-brief.md`, `presets/emotions.json`, the decision rule in SKILL.md, `cine.py plan` (every decision carries a *why*) |
| 2 | Visual intelligence / footage analysis + searchable index | built | `ingest.py`, `footage.py` (shots, camera move, shot size, light, duplicates, score, FTS search), contact sheets + `annotate` |
| 3 | Visual storytelling and metaphor | guided | §A below; b-roll is chosen by visual description, never by transcript alone |
| 4 | Retention engineering + retention map | built | `retention.py` (hook, dead zones, overload, energy peak, attention-risk curve PNG) |
| 5 | Music intelligence | built | `music.py` (BPM, beats, downbeats, phrases, drops, builds, breakdowns, sections; cut strategies on/before/after the beat; `fit` a bed to the edit and the payoff) |
| 6 | Advanced motion design | guided + engine | `references/transitions-motion.md`, `transitions.py`, HyperFrames via `viral.py` / `hf_gfx.py` |
| 7 | Typography and caption intelligence (per sentence) | partial | `references/captions.md` (10 styles, per-sentence upgrade rule); engine styles: hormozi, luxe, clean |
| 8 | Compositing / VFX library | partial | text behind the subject (person matte), product popups, b-roll overlays, tracking crop. Sky replacement, object removal and rotoscoping beyond the person matte are **not** built |
| 9 | Cinematography and footage repair | partial | built: HDR tone-map, Apple Log transform, deinterlace, VFR conform, exposure/WB correction, tracking reframe. Not built: stabilisation (ffmpeg `vidstab` is available; see §B), denoise, upscaling models |
| 10 | Shot matching and continuity | built + guided | `color.py --match-ref`, colour QC shot match (inserts excluded), `footage.py` duplicates; continuity checks in §C |
| 11 | Silence and restraint audit | guided + measured | `references/sound/08-silence-contrast.md`; `retention.py` overload check; SFX density caps per emotion; decision rule |
| 12 | Audio engineering and mastering | built | `sfx.py` (vocal chain, frame-anchored SFX, two-pass −14 LUFS master), `cine.py run` master + 1 s end fade, `qc.py` audio checks |
| 13 | Footage-to-narrative matching | built + guided | `footage.py search "...line about X"` (finds the line, then b-roll for it, excluding takes of the line itself); `cine.py plan` cutaways per long sentence |
| 14 | Pacing and energy maps | built | `retention.py` energy curve + peak position; ASL targets per emotion; `style_dna.py` cut-rate curve |
| 15 | Platform delivery profiles | built (verify specs) | `presets/delivery.json` (verified vs consensus marked), `conform.py` export presets, `qc.py --platform` |
| 16 | Automation and tool selection | built | `ingest.py doctor` tests real encoders/decoders/filters; §D tool matrix |
| 17 | Render performance and time estimation | built | `doctor` throughput, `ingest.py estimate`, `cine.py` per-stage timings |
| 18 | Automated QC + render → inspect → correct loop | built | `qc.py` (visual, audio, colour with source-vs-grade attribution, captions, story), `color.py qc`, `retention.py`; loop in §E |
| 19 | Self-improving post-production reports | built | `report.py make` / `metrics` / `patterns`. Never invents performance; needs ≥ 5 real data points before reporting trends |
| 20 | Style DNA with blendable percentages | built | `style_dna.py extract/blend/show/compare`. Measures proportions and rhythm, never copies frames, music or graphics |
| 21 | Asset library with licensing / provenance | guided | §F; Epidemic Sound licence rule: fresh download per video |
| 22 | Creator editing bible | built (template + Aura) | `templates/creator-bible.md`, `examples/aura-miami-bible.md` |
| 23 | Accessibility | partial | QC: flashing (WCAG 2.3.1), caption reading speed, contrast guidance; §G |
| 24 | Creative A/B testing | guided + built tracking | §H; variants tracked with `report.py metrics` |

## A. Visual storytelling and metaphor (guided)
- Every b-roll shot must *say* something the line doesn't:
  - **literal:** shows the thing named
  - **metaphor:** shows a feeling ("working in silence" → an empty office at night)
  - **proof:** product, numbers, a result
  - **contrast:** "everyone says X" over the opposite image
- **Match-cut metaphors:** shape-to-shape or motion-to-motion across ideas (before → after, plan → result).
- **Visual motifs:** repeat one image (a door, a light, the logo) at the start and end, so the film feels designed.
- **Reaction and stakes:** a cutaway to someone reacting raises the value of what was said [O0qkkexHqZw].
- **Hide and reveal:** the payoff object is partially obscured or out of focus until the line lands [Xqy9L-88wcw].

## B. Footage repair (guided recipes)
- **Shaky handheld:** ffmpeg `vidstabdetect` + `vidstabtransform`, smoothing 15–30. Crop zoom ≈ 5%: say so, it costs resolution.
- **Noise:** `hqdn3d=2:1:3:3` (light) or `nlmeans` (slow). Grain afterwards hides residual noise.
- **Over-sharpened phone footage:** a slight `gblur=sigma=0.4` before grading, then grain.
- **Mixed white balance in one shot:** correct for the face, not the window.
- **Mismatched frame rates:** keep a section on one rate. 60p clips become 2× slow motion on a 30p timeline (`setpts=2*PTS`).

## C. Continuity checks (guided, run before export)
- Screen direction and eyelines are consistent across cuts (the 180° rule), unless broken on purpose.
- Props and wardrobe match across cut takes (jump cuts between days look like errors).
- Lighting direction doesn't flip between two shots of the same moment.
- Audio continuity: room tone is consistent; fill gaps with room tone, not digital silence.

## D. Tool selection matrix (verified on this machine by `doctor`; re-verify per machine)
| Job | First choice | Fallback |
|---|---|---|
| Decode/encode | FFmpeg 6+ (x264/x265/ProRes) | hardware encoders if `doctor` proved them |
| Speech → words | faster-whisper (small, int8) | — |
| Person matte / pose | MediaPipe | — |
| Shots, motion, sharpness | OpenCV | — |
| Beats, sections | librosa | — |
| Motion graphics, captions | HyperFrames (HTML → video) | ffmpeg drawtext for plain subtitles |
| Colour | `color.py` 3D cubes + ffmpeg `lut3d` | — |
| Sound effects | Epidemic Sound via the Higgsfield connector | user-supplied licensed packs |
| Music | user-licensed track + `music.py fit` | generated (needs explicit approval of credits) |

## E. Render → inspect → correct loop
1. Render.
2. Run `qc.py` + `retention.py`.
3. Look at 4–6 frames (hook, every graphic beat, payoff, last frame) and listen to the hook and the ending.
4. Fix FAILs first, then WARNs that hurt the brief.
5. Re-render only what changed (windowed HyperFrames renders, per-shot grade).
6. Stop when there are no FAILs and every remaining WARN has a written reason (an intentional low-key look, source-baked crush).

## F. Asset library, licensing and provenance
- Every asset in a project gets a row: file, source, licence, licence proof (URL or receipt), download date, who downloaded it, where it's used.
- **Epidemic Sound** (Higgsfield connector): the licence requires a fresh download for each video or regeneration. Never reuse a file across projects.
- **Music:** platform-library music in-app is fine for organic posts. Paid ads need a commercial licence.
- **Never** use ripped audio, footage or fonts. Fonts here are bundled with licence-compatible sources (`assets/fonts`).
- **AI-generated media:** label it in the provenance row, and follow platform disclosure rules.

## G. Accessibility
- Captions on all speech (sound-off viewing), ≤ 20 cps, high contrast (≥ 4.5:1), inside the safe zone.
- No more than 3 flashes per second (QC FAIL). Avoid large saturated-red flashes.
- Don't put essential information in colour alone (a red/green price change also needs a word or icon).
- Loudness at −14 LUFS with an LRA of 5–9. Dialogue intelligible over music (music ducked 8–12 dB under speech).
- Alt text and description in the post copy for key visuals (handled at posting, noted in the report).

## H. Creative A/B testing (guided; never claim a winner without data)
- **Test one variable at a time:** the hook line, the first frame, caption style, music, or length.
- **Make variants cheaply:** they share the ingest and plan, differing only in the EDL or the graphics config.
- Name variants `name_A`, `name_B`. Record real results per variant with `report.py metrics`.
- **A difference is only a signal** with enough views (rule of thumb: ≥ 1–2k views each, similar posting time and audience). Otherwise report "inconclusive".
- Feed confirmed winners into the creator bible; feed losers into the do-not list.
