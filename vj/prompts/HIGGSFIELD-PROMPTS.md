# BLG — Billy's show, Dec 19 — Higgsfield prompt pack v2 (exact, 16:9)

**What was analysed:** 9 links/files, which are **7 unique videos**. The Pinterest pin is the same clip as the glassvoid file, and reels `Dba_Oh6DYOt` and `DXRxcFeIV7z` are the same edit.

**How:**
- Every cut was detected by scene-change analysis and timed to ±0.04 s.
- Every shot was inspected at its start, middle and end frame.
- Colours were measured from the actual pixels (k-means over every shot), not guessed.

---

## How to get an EXACT result (read first)

1. **Model:** Seedance 2.5.
2. **Mode:** `omni_reference`. Upload the original reel as **video_references**. Upload 2–3 screenshots of its key frames as **image_references**. Then paste the prompt. The text alone describes; the reference clip locks the look, motion and pacing. Without it, no model will match.
3. **Duration:** set the **"Gen length"** given for each video. That is the reel's true length; several reels are shorter than 15 s. To reach 15 s, run Seedance 2.5 again in **video_extension → forward** mode with the "Extension prompt" given.
4. **Aspect ratio 16:9, resolution 1080p, audio OFF, bitrate high.**
5. **Micro-cuts:** cuts shorter than 0.1 s (1–3 frames) are often merged by the model. If a take loses them, re-roll, or splice the missing flash frames in an editor; I can do that.
6. **Literal 1:1 copy:** use Seedance 2.5 **video_edit** with the original reel as input, and only describe what to change (16:9 reframe, Billy's face, BLG text). That is the closest thing to a copy. These reels are other artists' work, so get the creator's permission before showing a near-copy at a paid event.

---

## 1 · GLASS VOID  (file `glassvoid.mp4` = pin.it/5AK3DV6Re)

- **Source:** 13.30 s, 30 fps, 57 shots.
  - The pacing is fast because the light inside the body flickers and swaps patterns every 0.07–0.20 s. Camera cuts are fewer, about 9 real setups.
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#032872` | 35% | navy shadows |
  | `#1247A9` | 22% | cobalt |
  | `#3F70D2` | 13% | mid blue |
  | `#7699EC` | 10% | periwinkle |
  | `#A5BCF9` | 10% | pale blue |
  | `#CEDCFD` | 7% | blue-white highlights |

  45% of the frame is near-black.
- **Gen length:** 13 s, then extend 2 s.

```
13-second abstract music visual, 16:9, strictly monochrome electric cobalt blue. The only colours: navy shadows #032872, cobalt #1247A9, mid blue #3F70D2, periwinkle #7699EC and blue-white highlights #CEDCFD on pure black. Nearly half of every frame is black.
LOOK: high-end 3D render (Octane/Redshift), shallow depth of field f/1.4, big soft circular bokeh, halation bloom around every highlight, fine film grain, subtle lens dust.
SUBJECT: a slim, smooth, featureless female mannequin with a bald egg-shaped head, no hair, no eyes or only a soft suggestion of facial features, elegant neck and shoulders. She is made of dark, glossy, semi-transparent black glass, like wet obsidian resin. The surface is thin and hollow, so the inner wall of the skull is visible through the glass. Every silhouette edge carries a crisp thin white-blue fresnel rim line. INSIDE the glass body lives liquid light: glowing white-blue marbled contour bands like agate rings, a thermal topographic map or lava-lamp swirls. These bands slowly flow, ripple and morph, sometimes forming concentric target rings, sometimes long river-like veins, sometimes a fine glittering halftone dot texture or a woven fabric-like micro-texture. The light inside switches on and off in a fast stutter on the beat.
STAGING FOR 16:9: subject on the right third, black negative space and bokeh on the left two thirds.

TIMELINE (exact):
0.00–2.50s: ONE continuous shot. Medium shot of the glass mannequin's head and shoulders in three-quarter back view, facing left. A bright white liquid-light vein curls over her shoulder blade and down the spine, and her skull glows faintly from inside. Behind her, a crowd of identical glass heads stands in a row, dissolved into soft blue bokeh orbs. The camera orbits slowly counter-clockwise and cranes down. By 2.0s it has swung under her into a low angle looking up at her chin and raised right arm. Lightning-like white light veins run down her chest, tiny particles float in the air, and a bright light point flares at her hip.
2.50–3.27s: two quick low-angle close-ups of the torso and neck from below. A single jagged white light vein runs vertically from her throat down the sternum, like a lightning bolt inside the glass.
3.27–3.50s: three flash frames (0.07s each). A tilted close-up of her shoulder and neck flooded with bright white wavy contour lines, then a close-up of the back of her head with a glowing cavity.
3.50–5.27s: STROBE SEQUENCE, same camera angle: the back of her head and right shoulder, seen from behind and slightly above, the camera pushing in very slowly. The light pattern inside her skull changes every 0.1–0.2s: (a) skull dark with only the rim line; (b) a bright hollow ring around the skull cavity; (c) the skull filled with sparkling glitter dots; (d) dense swirling agate rings; (e) one big glowing concentric target with a white-hot centre; (f) a single bright spot inside a ring. Meanwhile the shoulder and upper back are covered in flowing white marble bands and glossy highlights. Some frames are almost fully dark.
5.27–5.90s: hard cut to an extreme close-up of a realistic young woman's face in pure profile facing LEFT: forehead, nose, closed lips, chin, neck. She is nearly black, lit only by a thin blue rim line tracing the profile edge, with a few tiny blue bokeh dots behind. On the back of her jaw, a small patch of glittering liquid light flickers on and off.
5.90–7.10s: same profile, now the light INSIDE turns on. 5.90: her skin glows softly. 6.07: full overexposure: the whole head and neck become luminous blue-white, like a lamp, with a soft fabric-like skin texture. 6.20–6.47: the glow collapses into thin glowing contour lines along her jaw and ear while the rest goes dark. 6.47–6.80: the rim line only. 6.80–6.87: two frames of full white-blue overexposed glow again. 6.97: black silhouette with rim. 7.07: soft glow returning. The camera is locked, with a very subtle drift.
7.10–9.37s: wide full-body shot. The glass woman stands in a black void in a slow, sensual dance pose: weight on one leg, right arm reaching up and out to the upper left, left hand on her hip, hips swaying. One huge, very defocused blue light orb sits behind her on the left. Her body surface shows a rippling dotted wave texture like sound waves, with a bright light core glowing in her belly. Every 0.2s the internal light flickers between bright (body veins and rim glowing) and almost dark (only the rim). The camera drifts slowly to the right.
9.37–10.93s: close-up of the glass head and shoulders in three-quarter front view facing RIGHT. The whole head, face and neck are wrapped in bright neon white-blue swirling marble patterns, like liquid agate or psychedelic topographic lines, and the pattern morphs into a completely new design every 0.2s. Alternating frames: fully lit and overexposed (white swirl bands over the cheek and skull) / dark (only thin contour lines and the rim visible, with horizontal ribbed scanlines across the neck) / glitter-dot version. Bright bands flow across the shoulders and chest at the bottom of frame.
10.93–12.47s: one continuous dark shot. The mannequin sits in the void with one knee raised and her arm resting on it, in three-quarter view, almost black, lit by a faint blue rim. A faint cloudy glow inside her chest pulses. The camera arcs slowly from left to right around her and rises.
12.47–12.93s: sudden burst. Her entire torso fills with bright white-blue liquid light and marble swirls, then dims.
12.93–13.30s: back to dark, rim only, holding.
CAMERA LANGUAGE: weightless slow orbits and push-ins, never handheld. All energy comes from the internal light stuttering on the beat and the hard cuts.
MOOD: intimate, sensual, hypnotic, futuristic.
```

**Extension prompt (+2 s):** `Continue: the seated glass mannequin slowly turns her head toward camera, internal liquid light swells from her chest into her whole body in one smooth bloom, then everything fades to black.`

---

## 2 · OUT OF MY MIND  (reels `Dba_Oh6DYOt` = `DXRxcFeIV7z`)

- **Source:** 6.42 s, 33 shots. Average shot length is 0.19 s; the shortest are 0.04 s (1 frame) and the longest 0.92 s.
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#022A6E` | 22% | deep navy |
  | `#B7CEFB` | 18% | pale ice blue |
  | `#92B2F2` | 16% | light blue |
  | `#0748A4` | 15% | cobalt |
  | `#286FCC` | 15% | mid blue |
  | `#5C90E1` | 11% | sky blue |

  38% of the frame is black.
- **Gen length:** 7 s, then extend twice by 4 s (≈15 s).

```
7-second hyper-fast editorial music-video montage, 16:9, monochrome cobalt duotone: deep navy #022A6E, cobalt #0748A4, mid blue #286FCC and pale ice blue #B7CEFB on pure black. No other colours. Gritty 35mm film grain, slight digital moiré, crisp high contrast. Hard cuts only, no transitions, very many single-frame flashes. The model is a young woman with dark eyebrows, long lashes and a natural face, looking straight into the lens with an intense, slightly frightened stare.
VISUAL ELEMENTS (all blue-tinted):
[EYE-HUD] extreme macro of one eye, filling the frame width, overlaid with a glowing white circular HUD ring made of thin double arcs and dashed digital lines, with horizontal rows of tiny white data dashes under the eye. A bright horizontal light bar crosses the frame and splits the image into bright top / dark bottom.
[SLIT] a pure black frame with only one thin horizontal rectangular window (about 1/6 of the frame height, about 1/4 of the width) showing a crop of her eye, or her nose and lips. The window sits at a different position each time.
[TEXT] the words "OUT / OF MY / MIND" on three stacked centred lines, in a white-blue LED dot-matrix display font with a slight glow.
[WAVE] a full-frame texture of white zig-zag chevron waveforms on blue, like an oscilloscope or a heart-rate monitor wall, with a narrow vertical band where the pattern breaks.
[SHARDS] on a bright pale ice-blue background, hundreds of dark navy angular glass shards fly and tumble toward camera in slow motion. A wide diagonal white light bar cuts across from lower left to upper right, with white spark streaks.
[RINGS] on black, concentric neon-blue circles made of broken double arcs and glowing grainy lines. A small ring expands into giant rings that pass beyond the frame edges. Inside one ring, a glitchy scribbled glyph. Vertical dotted particle rain.
[HALL] a wide symmetrical one-point-perspective shot of a dark empty underground concrete parking hall: low ribbed ceiling with pipes and light strips, a mirror-wet floor. At the far end, a wide glowing LED screen shows her eyes, reflected in the puddles. Very dark, mostly black.
[FACE-BAR] a dark close-up of her face, nose and lips, with one bright horizontal band of light across her eyes only.
EXACT CUT LIST:
0.00–0.40 SLIT (small window, right of centre, showing her eye and cheek, dark)
0.40–0.44 EYE-HUD (glitching ring around the eye)
0.44–0.48 EYE-HUD (overexposed, eye half-closed, pale)
0.48–0.56 EYE-HUD (eye wide open, rings top and bottom, dashed lines)
0.56–0.60 EYE-HUD (bright brow and lashes on top, dark bar below with data dashes)
0.60–0.72 EYE-HUD (open eye, dashes, darker)
0.72–1.52 HALL (fades up from black, slow push in)
1.52–1.68 TEXT on dark navy
1.68–1.76 WAVE (2 frames)
1.76–1.80 dark blue frame with a scattered dotted data waveform, and a zig-zag strip down the right edge
1.80–2.00 SHARDS (3 quick variants)
2.00–2.80 black → tiny RINGS dot at centre expanding into a large double ring with a glyph inside
2.80–2.88 TEXT on a dark wavy-line moiré background
2.88–2.96 TEXT superimposed over a bright ice-blue close-up of her face (eyes at top, lips at bottom), the whole frame covered in fine horizontal wavy scan lines
2.96–3.00 black with only a thin strip of hair at the top edge
3.00–3.32 SLIT (small window, right side, her eye)
3.32–3.56 EYE-HUD ×4 (repeat of the 0.40–0.72 sequence)
3.56–4.16 HALL (darker, the LED screen shows her eyes)
4.16–5.08 RINGS: giant arcs at the top and bottom edges rushing outward → black → a diagonal white light bar with flying sparks
5.08–5.20 SHARDS (dark navy shards and a light beam on pale blue)
5.20–5.44 RINGS (a small centred double ring on black)
5.44–5.68 FACE-BAR (×2, slight push)
5.68–6.42 HALL fading to black, faint shards dissolving
STAGING FOR 16:9: the TEXT stays centred; SLIT windows land on a 3×3 grid; the HALL is perfectly symmetrical.
```

**Extension prompt (+4 s, run twice):** `Continue the same montage with the same rules and pace: new angles of the EYE-HUD, SLIT, RINGS, SHARDS, WAVE and HALL shots, cuts every 0.1–0.3s, TEXT "OUT OF MY MIND" once more, ending on a ring collapsing to a dot on black.`

*For Billy's version, replace the text with `ALL I NEED IS BLG`.*

---

## 3 · PRISM EYES  (reel `DbTNgXJNsUm`)

- **Source:** 8.01 s, 39 shots.
  - Average shot length is 0.21 s; the longest is 0.80 s (0.64–1.44 s).
  - The frame is always split by a vertical seam at the centre.
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#0145AC` | 24% | cobalt |
  | `#012467` | 21% | navy |
  | `#01348A` | 20% | deep blue |
  | `#1762CF` | 15% | bright blue |
  | `#4E87E8` | 10% | mid blue |
  | `#9BBAFB` | 8% | pale blue |

  31% of the frame is black. The image is almost pure blue; red and green are near zero.
- **Gen length:** 8 s, then extend 7 s.

```
8-second hypnotic music visual, 16:9, monochrome saturated electric blue (navy #012467, cobalt #0145AC, bright blue #1762CF, pale blue #9BBAFB) with white-hot centres on black. No other colours.
CONCEPT: filmed through a kaleidoscope of two vertical mirror panels meeting at the exact centre of the frame. A thin vertical seam line always runs top to bottom through the middle, and the left and right halves are mirrored, slightly offset, angled reflections of each other. The horizon and vanishing point sit EXACTLY at the frame centre.
SUBJECT: a young woman's open eyes with long lashes, in extreme close-up at frame centre height. Because of the mirrors, one eye appears on the left half and its reflection on the right half, both staring toward the central seam.
SIGNATURE EFFECT: an extreme radial zoom-blur and long-exposure light streaks exploding outward from the central vanishing point, like warp speed. Dense fans of thin white-blue rays shoot mostly downward and upward from the centre, with streaks of tiny bokeh beads along the rays. Lens flares and starbursts at the centre.
SECOND ELEMENT: an architectural tunnel of nested HEXAGONAL portals. Flat-ended hexagon frames with glowing white-blue edges, seen from inside a corridor. The nearest hexagon edge is bright white like a lightbox and blooms; the further ones darken. Usually only the right-hand half-hexagon ")" and its mirrored left half "(" are visible on each side of the seam, with angled glass panels and prism facets catching light.
EXACT RHYTHM (each beat is a hard cut):
0.00–0.64: eyes on both sides of the seam, streaked by radial rays; dark at the centre with a bright pupil reflection.
0.64–1.44 (longest shot): the camera pushes through the centre, a bright eye on the right, rays fanning down, a glass panel angled on the right.
1.44–1.72: overexposed white-blue burst, rays from the centre filling the lower half.
1.72–2.36: eyes half-visible at the left and right edges, a dark centre with a star point, blue bokeh streaks slanting in.
2.36–2.60: a dark frame, with only a thin eye reflection on the right.
2.60–3.04: a bright double-eye frame, both eyes clearly visible with lashes, rays streaking.
3.04–4.12: a pure light-ray explosion from the centre point, no face, rays rotating slightly; a bright starburst at 3.5.
4.12–4.36: the HEXAGON TUNNEL, a bright half-hexagon portal on the right with a glowing white edge, a dark corridor, the seam in the middle.
4.36–4.52: an overexposed pale-blue frame, a hexagonal corridor fully lit like white glass.
4.52–5.12: eye at the left edge, a bright mirror panel at the right.
5.12–5.32: a dark frame, a faint mirrored panel and a thin light line.
5.32–5.56: the hexagon tunnel with a tiny sparkling eye at the centre between the portals.
5.56–5.76: both hexagon halves, bright white edges on the left and right, a dark seam centre.
5.76–5.92: a soft overexposed ray fan.
5.92–6.24: the hexagon tunnel again, then a radial burst.
6.24–6.48: a bright hexagon portal on the right, a dark corridor.
6.48–7.16: the radial burst over the eyes, then the hexagon pair again.
7.16–8.01: dark frames with thin light lines, eye remnants, a last hexagon pair, fade.
CAMERA: constant forward dolly through the centre, slight roll wobble ±3°, the zoom-blur strength pulsing with the beat.
TEXTURE: crisp glass reflections, volumetric haze, anamorphic flares, fine grain.
```

**Extension prompt (+7 s):** `Continue the same kaleidoscopic mirror-seam sequence with the same cut rhythm: the eyes, radial warp rays and the hexagon portal tunnel alternate every 0.2–0.5s, the intensity builds, and it ends on a central white starburst at 14.5s.`

---

## 4 · CORAL SCAN  (reel `DX2QBn3N2Tb`)

- **Source:** 5.79 s, 24 fps, 36 shots.
  - Average shot length is 0.16 s.
  - The longest shots are 0.75 s (3.54–4.29), 0.50 s (5.04–5.54) and 0.42 s (0.79–1.21).
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#5744A0` | 19% | violet |
  | `#897BD7` | 19% | lavender |
  | `#372359` | 17% | aubergine shadow |
  | `#C9B6EA` | 16% | lilac highlight |
  | `#8F2928` | 13% | dark coral |
  | `#E27D80` | 13% | salmon coral |

- **Gen length:** 6 s, then extend 9 s.

```
6-second glitch-art music visual, 16:9. Palette ONLY: violet #5744A0, lavender #897BD7, lilac highlight #C9B6EA, deep aubergine shadow #372359, with glowing coral/salmon #E27D80 and dark coral #8F2928, on black.
SUBJECT: a young woman with her head tilted back and chin up, eyes closed, lips slightly parted, in ecstatic profile facing right, her hand resting on her throat and jaw. She exists as a DIGITAL 3D SCAN: parts of her are soft photographic violet skin, and other parts dissolve into a dense point-cloud of tiny glittering dots, like photogrammetry or LiDAR (fine violet, blue and teal specks).
CORAL SCAN LINES: one or two glowing coral-red lines made of beaded particles, like a string of tiny lava pearls, trace the contour of her profile with a small offset: forehead, brow, nose, lips, chin, throat. The line wobbles and jitters as if drawn by a laser scanner, and loose coral particles and embers scatter and drift around it.
GLITCH: horizontal slit-scan tearing. Bands of her face stretch sideways into streaked lilac-white horizontal light lines, like a corrupted video scan. Bright white-lilac horizontal light bars flash across the frame.
BACKGROUND: black, with large out-of-focus glowing coral-salmon blocks and a fine wavy moiré weave texture.
CAMERA: macro, extreme shallow depth of field, slow drift around the head, framing alternating between tight crops of the profile, the cheek point-cloud, the throat and the hand.
EXACT RHYTHM (hard cuts):
0.00–0.29 profile with a horizontal white light streak through the face, coral beads along the brow
0.29–0.50 coral line down a point-cloud cheek, a salmon block on the left
0.50–0.79 face torn by slit-scan glitches, coral contour, lilac bars
0.79–1.21 dark frame with one bright coral line tracing her profile, a violet cheek glow on the left
1.21–1.54 profile tilted back, point-cloud jaw, coral line through the face, a salmon block at the lower left
1.54–1.83 three fast cuts: violet face with white glitch bars / coral line on black / point-cloud neck
1.83–2.29 particle swarm of coral beads over a violet point cloud, then a bright lilac overexposed face with the coral line (four 1–2 frame flashes)
2.29–2.79 coral contour over a dark profile with her hand on her throat, point-cloud cheek, a lilac glitch bar
2.79–3.17 full-frame soft salmon glow with point-cloud texture
3.17–3.54 six micro-cuts: scattered coral beads / bright lilac face / dark profile + coral line / glitching hand / point cloud / overexposed lilac-pink skin
3.54–4.29 longest shot: dark profile facing right, torn by horizontal white slit-scan bars, the coral line trailing behind
4.29–4.79 lilac face with a single coral line running vertically, a soft salmon glow
4.79–5.04 sharp profile in silhouette with coral beads, white horizontal glitch bars across the face
5.04–5.54 dark frame with only coral particle strings and a salmon blur, a thin white light line
5.54–5.79 point-cloud body with coral beads, white glitch bars
MOOD: ecstatic, sensual, digital, feverish.
```

**Extension prompt (+9 s):** `Continue in the same style and rhythm: new crops of the tilted-back scanned face, coral contour lines being redrawn, slit-scan tears on the beat, coral embers drifting, ending on a dark frame with one coral line fading.`

---

## 5 · ORBIT HEAD  (reel `DXhOLrlI7zd`)

- **Source:** 10.01 s, 24 fps, 6 shots joined by glitch transitions:
  - 0–1.79
  - 1.79–5.88
  - 5.88–6.00
  - 6.00–7.92
  - 7.92–9.79
  - 9.79–10.01
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#102662` | 29% | navy |
  | `#0E49A2` | 23% | cobalt |
  | `#CEC1DC` | 14% | cold skin highlight |
  | `#648BD9` | 11% | mid blue |
  | `#5D2C60` | 10% | purple, where red light mixes with blue |
  | `#AC3A4A` | 10% | red trails |

  Only 23% of the frame is dark.
- **Gen length:** 10 s, then extend 5 s.

```
10-second music visual, 16:9. Palette: navy #102662, cobalt #0E49A2, mid blue #648BD9 and a cold white-lilac skin highlight #CEC1DC, plus neon red-orange light trails (#FF2A1E core, #AC3A4A glow) whose bloom mixes into purple #5D2C60.
SUBJECT: one androgynous young person with a smooth shaved head, strong cheekbones, full lips and a calm neutral expression, eyes open looking forward, in a three-quarter profile facing RIGHT. Lit by one hard cold blue-white key light from the upper left, so the top of the skull, brow, cheekbone and nose glow white-blue and the rest falls into deep blue. The skin has a subtle digital point-cloud grain. From the neck and shoulders down, the body dissolves into dark blue crystalline beads and glittering particle dust, like a mineral sculpture breaking apart.
LIGHT TRAILS: 3–5 thin neon red-orange light-painting ribbons (long-exposure light trails, each with a white-hot core and a red glow) orbit the head in fast elliptical loops like an atom model, passing in front of the face and behind the skull, crossing diagonally through the frame. When a trail sweeps close to the lens it becomes a huge soft red-white flare that tints the whole frame red-purple.
GLITCH: about every 0.5 seconds, horizontal glitch slices. Thin horizontal bands of the head (skull, eye line, mouth) smear and stretch sideways into streaked lines and stepped echoes, then snap back. A vertical stack of displaced copies of the skull appears behind the head for a few frames.
BACKGROUND: dark blue fog with out-of-focus blue shapes.
STAGING FOR 16:9: the head on the right third, large, cropped at the shoulders; the left two thirds for the trails and glitch echoes.
EXACT TIMELINE:
0.00–1.79: medium close-up. A strong horizontal glitch smear tears through the face at 0.00, resolves into the clean profile by 0.9; red arcs loop over the skull and behind the neck. The head slowly turns a little toward camera.
1.79–5.88: same framing, slightly closer. The trails orbit faster. Glitch smears hit at about 2.0, 3.0, 4.0 and 5.0. A red trail draws a full ellipse around the face at 3.8. At 5.6–5.88 a thick diagonal red light beam slashes from lower left to upper right right in front of the face, blooming the whole frame red.
5.88–6.00: three-frame glitch transition: horizontal tears, the head displaced.
6.00–7.92: a slightly wider angle with the ear visible. Glitch-echo copies of the skull stack vertically above the head; red trails cross in an X in front of the face. At 6.9 a red flare bursts across the top of the skull.
7.92–9.79: a tight profile. Red ellipses swirl continuously around the head, with horizontal glitch slices at 8.0 and 8.8, and a large red loop under the chin.
9.79–10.01: the final glitch tear, red trails crossing in front of the face, a bright red flare.
CAMERA: locked tripod medium close-up with a slow subtle push-in, micro-shake on the glitch hits.
TEXTURE: shallow depth of field, film grain, soft chromatic aberration, glowing bloom.
MOOD: powerful, hypnotic, sci-fi.
```

**Extension prompt (+5 s):** `Continue the same shot: the red light trails accelerate into tighter orbits, glitch tears hit on every beat, the head slowly turns to face the camera, and a red flare washes the frame at the end.`

*For Billy's version: upload a photo of Billy as an image reference and add `the person is the man in the reference image` to the prompt.*

---

## 6 · LIQUID HOURGLASS  (reel `DU_DOmQjQcB`)

- **Source:** 20.18 s, 25 fps. It has only 4 shots, all slow and continuous:
  - 0–6.80
  - 6.80–11.44
  - 11.44–19.44
  - 19.44–20.18
- **Measured palette:**

  | Hex | Share | Role |
  |---|---|---|
  | `#01286E` | 36% | navy |
  | `#0749AA` | 25% | cobalt |
  | `#2667CD` | 15% | bright blue |
  | `#5889E4` | 9% | mid blue |
  | `#90AFF5` | 7% | pale blue |
  | `#CEDEFD` | 4% | blue-white |

- **Gen length:** 15 s. The timings below are compressed from the 20 s original. For the full original, set 20 s and multiply the times by 1.33.

```
15-second slow, hypnotic 3D music visual, 16:9, monochrome electric blue (navy #01286E, cobalt #0749AA, bright blue #2667CD, pale #90AFF5, blue-white #CEDEFD) on a deep navy-black starfield with tiny sparse white stars.
SUBJECT: a large floating hourglass-shaped glass sculpture: two square-based truncated glass pyramids joined at a narrow waist, like a crystal bow-tie or a sand timer. Its long axis is tilted about 50° (bottom-left to top-right). It is thick, clear, refractive glass with sharp bevelled edges that catch white specular lines, and dark brushed-metal end caps with fine ribs on the outer faces. INSIDE, the glass is filled with luminous blue liquid and smoke-like plasma: white wisps, foamy bubbles and glowing ripples swirl slowly. In the narrow waist, two glowing white crescent shapes face each other like ")(", electric arcs flicker between them, and a fizz of tiny bright bubbles rises. The whole object emits a soft blue glow into the surrounding space.
STAGING FOR 16:9: the object centred, its diagonal running from the lower-left third to the upper-right third, black space and stars around it.
EXACT TIMELINE:
0.00–5.10 (one continuous shot): starts on a medium-wide view of the whole hourglass. The camera immediately dives in and glides along the glass surface toward the waist. By 1.5s the frame is filled with the thick glass wall: refraction distortion, swirling white liquid inside, a long white reflection streak sliding along the bevelled edge. 2.0–3.0s: close on the waist, the ")(" crescents glowing and pulsing, foam bubbles. 3.0–4.5s: extreme macro inside the glass, the camera floating in glowing liquid, with big soft bright shapes, a white crescent arc and caustic ripples. 4.5–5.1s: a sliding white reflection grows into a full overexposed bloom of blue-white light.
5.10–8.60 (continuous): cut to the inside, close to the waist. A bright crescent arc and a lightning filament, fizzing white particles rising like champagne. The camera pulls back smoothly through the glass wall, revealing the upper pyramid full of white smoke swirls and the metal cap. By 8.6 the whole object is in frame at medium-wide.
8.60–14.60 (continuous): wide shot. The hourglass small at the centre of the starfield, rotating very slowly on its long axis. Its inner light breathes, dimming to faint at about 11.5, with flickers of arcs at the waist, then gradually brightening as the camera drifts slowly back in. By 14.6 it glows strongly again.
14.60–15.00: bright wide frame, the object glowing at full intensity, two bright stars at the top right.
LOOK: Octane render, ultra-detailed glass refraction and caustics, volumetric glow, bloom, gentle lens dust, slow and weightless, calm hypnotic mood.
```

---

## 7 · AURA DOUBLE  (reel `DKxdxGEt4db`)

- **Source:** 3.83 s, 25 fps, 5 shots:
  - 0–0.28
  - 0.28–0.83
  - 0.83–2.02
  - 2.02–2.53
  - 2.53–3.83

  Inside each shot the aura's effect changes every 0.1–0.2 s.
- **Measured palette:** 63% of the frame is near-black. The highlights are:

  | Hex | Share | Role |
  |---|---|---|
  | `#E7ECFC` | 29% | white-blue |
  | `#ACC1ED` | 16% | pale blue |
  | `#6C8ECF` | 12% | mid blue |
  | `#13499D` | 9% | cobalt |
  | `#172A5F` | 22% | dark navy |

  The aura also shifts to violet `#8E6BFF`, mint-teal `#5BFFD0` and lavender-pink `#E6B8FF` on some frames.
- **Gen length:** 4 s, then extend 11 s (or generate 15 s with the full timeline below).

```
15-second music visual, 16:9, black void. The real head is almost black; all the colour lives in the light aura, which shifts between white-blue #E7ECFC, pale blue #ACC1ED, violet #8E6BFF, mint-teal #5BFFD0 and lavender-pink #E6B8FF.
SUBJECT: a realistic young woman in perfect side profile facing RIGHT, hair slicked back into a low bun, calm and motionless, eyes open, on the RIGHT half of the frame. She is a near-black silhouette, lit only by a thin cool rim light along her forehead, nose, lips, chin and the back of her head; the inside of her face is barely visible. Directly BEHIND her, to the LEFT and slightly larger, is a luminous holographic DOUBLE of her exact profile: her aura, made of pure light. The aura's face edge sits a few centimetres behind the back of her head, so the two profiles face the same way, one dark and one glowing.
GROUND: the lower third is a field of glittering out-of-focus particle dust (teal, violet and blue bokeh specks), like a galaxy floor.
AURA STATES (cut between them):
(A) GLITCH SMEAR: the double tears into horizontal slit-scan streaks. Long horizontal light bars shoot out to the right, passing across and in front of the real dark head, like a corrupted data stream; the edges are jagged and pixel-stepped.
(B) SCANLINE HOLOGRAM: a solid glowing profile filled with dense fine horizontal scan lines and a halftone grid, like a CRT hologram, white-lavender or mint.
(C) ELECTRIC CONTOUR: only the outline of the profile as a jagged, flickering electric white-violet line, sometimes doubled with a second outline further right that crosses the real face.
(D) OVEREXPOSED BLOOM: a huge soft white-lavender glow in the shape of the profile.
(E) PARTICLE SMOKE: a soft, smoky, cloud-like glowing profile whose neck crumbles into streams of glittering particles that flow down into the dust floor.
EXACT TIMELINE:
0.00–0.28 (A) the aura and the real head both torn by horizontal violet-blue glitch streaks, particle floor visible
0.28–0.83 (A) a mint-teal smear: a horizontal beam of the aura shoots right across the dark head at eye level
0.83–2.02 one shot: (D) lavender-white bloom with jagged electric outlines (C) at 0.83 → (B) mint-teal scanline hologram at 1.4 → (A) blue-violet scanline smear flaring right over the head at 1.9
2.02–2.53 (C)+(A) a thin violet-white electric outline, plus short horizontal light dashes flying right across the real head's skull
2.53–3.83 one shot, the camera lower and closer: both profiles larger, the real face on the right; the aura (E) is a glowing smoky white-blue profile whose neck and chin dissolve into a cascade of sparkling particles pouring down into the glitter floor. Its colour cycles blue → violet → teal → lavender → mint, changing on every beat (about every 0.17 s).
3.83–15.00 continue cycling through A–E in the same rhythm, each state lasting 0.15–0.6 s. The camera pushes in very slowly. At 9.0 a full-frame white flash in the aura; at 12–15 a long (E) particle-smoke state shifting colours, ending on the dark silhouette against a fading glow.
LOOK: cinematic, shallow depth of field, soft bloom, fine grain, no text.
MOOD: mystical, electric, introspective.
```

---

## After generating
- These clips aren't beat-locked or looped. Send me the MP4s; I'll cut them to Billy's BPM, upscale them to 3840×2160 and sequence them for the set.
- **Credits:** the Higgsfield balance at the time of writing is 0.95 credits on the Creator plan. Top up before generating.
