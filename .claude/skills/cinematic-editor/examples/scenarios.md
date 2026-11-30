# Phase 9: eight scenarios, tested (2026-11-30)

**Test material:**
- Jake's Aura hallway clip, used as a 4K A-roll (re-encoded 4K test copies)
- the 4K/ProRes/HEVC/VFR test library
- an Aura product b-roll (One of None hoodie, 4K vertical push-in)
- a synthetic 117.5 BPM music bed with a breakdown and a drop

This is **not** 8 real shoots. Every scenario ran through the real tools, and what the tools decided is reported as measured. What footage a real shoot would need is stated separately.

Each scenario lists:
- **What the engine chose**: the planner's decisions, each with its *why*
- **Run**: what actually rendered or ran
- **Weakness found → fix**

## 1. Motivational (talking head or montage)
- **What the engine chose:**
  - emotion `motivation`, ASL 0.8–2 s
  - grade `motivational`: dark looks were skipped automatically because the footage median luma is 0.13
  - captions: keyword punch, plus a kinetic stack for the thesis line
  - music: minor-to-major, 120–140 BPM, drums
- **Run:** montage plan, 14 shots on the beat grid in 14 s; opener = the strongest shot, closer = the second strongest.
- **Weakness → fix:**
  - A *music-led* edit was impossible (the planner only knew talking-head edits). **Fixed:** `cine.py montage`.

## 2. Emotional story
- **What the engine chose:**
  - emotion `sadness`, ASL 3–7 s
  - pauses longer than 0.65 s are kept, breaths are kept, wider padding
  - grade `emotional_storytelling`; captions style 10 (poetic line); music sparse piano; strategy `emotional` (cut on phrases, slightly before the downbeat)
- **Run:** 4 A-roll pieces (31.8 s) vs 10 pieces for urgency. The pacing now really differs.
- **Weakness → fix:**
  - The first version cut every emotion identically (a fixed 0.45 s gap). **Fixed:** the gap is derived from the emotion's ASL (0.30 / 0.45 / 0.65 / 0.95 s).

## 3. Luxury montage
- **What the engine chose:**
  - emotion `luxury`, strategy `luxury` (cut 2 frames *after* the downbeat), slots ≥ 2 s: 7 shots in 14 s
  - grade `luxury_lifestyle`; no captions (no speech)
- **Run:** rendered from the originals in 2.2 min. Music is sample-exact (0.00 ms offset).
- **Weaknesses → fixes:**
  1. Montage shots from 1080p landscape needed upscaling for vertical, and the guard stopped the render. **Fixed:** the montage prefers shots that are native for the export.
  2. The grade's scene detector found 2 shots in a 7-cut montage, so one correction covered 6 shots. **Fixed:** EDL cut points are passed to `color.py --cuts`.
  3. The look crushed dim shots. **Fixed:** a self-checking grade predicts each shot's crush and clip and softens contrast/fade until the result is within limits. Highlights are handled by roll-off only (an exposure cut crushed dim shots).
  4. QC blamed the grade for crush that was baked into the footage. **Fixed:** source and output are compared at identical timestamps, and only the excess is attributed to the grade.

## 4. Fashion
- **What the engine chose:**
  - emotion `desire`, ASL 1.5–3 s; grade `fashion`; luxe serif captions
  - transitions: speed ramp, match cut; music: sensual groove
- **Run:** plan only (no fashion footage).
- **Real shoot needs:** detail inserts (ECU fabric and stitching), 50–60 fps for ramps, a clean product colourway.
- **Weakness:** product colour protection relies on preset choice (`product_commercial`) plus skin protection. A per-garment hue lock isn't automated.

## 5. Educational
- **What the engine chose:**
  - emotion `authority`, ASL 2–4 s; grade `clean_modern`
  - captions: clean subtitle, plus pop-number callouts for figures, plus a lower-third once
- **Run:** plan on the A-roll.
- **Weakness:** graphics for teaching (diagrams, step lists) need a HyperFrames scene per beat. Not auto-generated from the transcript; Claude designs them per brief.

## 6. Fast viral
- **What the engine chose:**
  - emotion `urgency`, ASL 0.5–1.5 s; gap 0.30 s gives 10 pieces in 29.9 s
  - grade `social_vibrant`; captions keyword punch plus numbers
- **Runs:**
  - the retention map on the existing Aura cut found **one dead zone, 23.2–25.8 s**, just over the 2.5 s fast limit
  - the energy peak sits in the hook (6%), not at the CTA
- **Weaknesses:**
  - Jump cuts within the same framing are under-detected in *reference* videos (style DNA reports a lower cut rate). Our own edits are exact because the EDL is known.
  - A wrong A-roll guess is possible when several clips contain the same speech. Pass `--aroll`.

## 7. Documentary
- **What the engine chose:**
  - emotion `trust`, ASL 2.5–5 s; grade `personal_brand`; clean subtitles plus a name tag
  - J/L cuts recommended; natural pauses kept
- **Runs:**
  - a recorder WAV synced to the camera at −1.370 s (exact) and replaced the scratch audio in the render
  - multicam: the same speech was matched across 7 clips within 0–20 ms
- **Weakness:** no speaker diarisation (who is speaking), so interviews with two voices need manual labels.

## 8. Product ad (Aura "buy one, get one")
- **What the engine chose:**
  - emotion `confidence`, structure problem → solution → proof → CTA
  - b-roll: the hoodie product shot inserted over the line it matches, picture only (the A-roll audio continues)
  - tracking crop from 4K to 1080×1920, native (×0.89 downscale)
  - grade `personal_brand`; −14 LUFS master
- **Run:** full pipeline, plan → render from 4K originals → grade → master → QC → report: **4.8 min**.
- **Weaknesses → fixes:**
  1. B-roll matched *alternate takes of him saying the line* (transcript match). **Fixed:** b-roll must match the visual description, and alternate takes are excluded.
  2. A centre crop cut him off while he walked. **Fixed:** a tracking crop (pose sampled each second, despiked, speed-limited, rendered as an animated crop from the original).
- **Remaining:**
  - Product popups and keyword reveals come from `viral.py` / HyperFrames on top of the graded export. They're a separate step, not yet chained inside `cine.py run`.
  - The crush metric counts a black tee as crushed shadow (true black fabric). Judge black garments by eye; for product shots, keep texture.

## Summary of weaknesses still open
| Weakness | Impact | Workaround |
|---|---|---|
| Same-framing jump cuts under-detected in references | style DNA understates cut rate | count from the reference by eye, or use the EDL for our own edits |
| No speaker diarisation | two-person interviews need manual speaker labels | label in the plan |
| No object/scene embeddings | object search needs Claude's sheet descriptions | `footage.py todo` → annotate |
| Graphics not chained in `cine.py run` | one extra command for popups/captions | `viral.py` on the graded export |
| Crush metric vs black clothing | false WARN | visual check; it's a flag, not a fail |
| Exposure correction capped at ±1 stop | very dark shots stay darker than the rest (shot-match WARN) | expose brighter on set; accept a low-key section, or relight with a mask |
| Real-device colour check | grades verified on scopes, not on a calibrated phone | check on a phone at 50% brightness before posting |
