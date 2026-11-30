# Caption encyclopedia: 10 styles

**Engine status:**
- `viral.py` ships `hormozi`, `luxe` and `clean` (config key `captions.style`).
- The other seven are full specs. Build them as HyperFrames caption groups (`/hyperframes` → `references/captions.md`), or search the registry first (`/hyperframes-registry`).

**Rules for every style:**
- ≤ 20 characters per second [Netflix, verified]; minimum 5/6 s per multi-word group.
- 1 idea per group; break at a natural phrase boundary, never mid noun phrase.
- Inside the 80% title-safe area *and* the platform UI safe zone (`presets/delivery.json`).
- Proofread the transcript before styling: brand names, numbers, slang.
- Captions answer the line; they never repeat a header already on screen.

Fields per style:
- **Use / emotion**
- **Avoid**
- **Type**: font, weight, size as % of frame width, case, tracking
- **Layout**: position, grouping
- **Motion**: in/out, duration, ease
- **Emphasis**: how key words are marked
- **Sound**: the paired SFX, if any
- **Cost**: render cost
- **QC**: checks specific to the style
- **Mistakes**

---

### 1. Hormozi / "keyword punch"  ·  engine: `hormozi`
- **Use / emotion:** urgency, value, persuasion. Education and offers. Holds attention on mute.
- **Avoid:** luxury, grief, slow storytelling. Never on every word of a 60 s film (fatigue).
- **Type:** heavy grotesk (Cabinet Grotesk 900 / Inter 900), 7–9% width, UPPERCASE, tracking −1%.
- **Layout:** centre, lower-middle (y ≈ 60–66%), 1–3 words per group.
- **Motion:** pop-in scale 0.8→1.0, 120–160 ms, back.out(2); cut-out on the next group (no fade).
- **Emphasis:** keyword in an accent colour (brand), or a yellow/green fill box. 1 keyword per group, max.
- **Sound:** none by default. A soft tick only on numbers and prices (−24 dB under VO).
- **Cost:** low.
- **QC:** cps ≤ 20; keyword ≤ 1 per group; not over the face.
- **Mistakes:** two accent colours; highlighting filler words; groups that split "for nine | to fivers".

### 2. Luxe serif reveal  ·  engine: `luxe`
- **Use / emotion:** premium, aspirational, calm confidence. Fashion, travel, Aura brand films.
- **Avoid:** fast-talk tutorials; dense numbers.
- **Type:** italic display serif (Boska 400i) for the key word at 1.4–1.6× the size of a thin sans (Satoshi 300) for the rest. Sentence case.
- **Layout:** off-centre to the open side of the frame (subject-aware placement via `subject_span`); 2–4 words.
- **Motion:** 300–450 ms per-word rise of 8–14 px plus opacity, power3.out, stagger 60–80 ms; out with a 200 ms fade.
- **Emphasis:** the serif word *is* the emphasis.
- **Sound:** none, or an airy swell on the payoff word only.
- **Cost:** low–medium.
- **QC:** serif legible at phone size (≥ 6% width); contrast ≥ 4.5:1 against the plate.
- **Mistakes:** serif on every word; drop shadows (use a soft vignette under the text instead).

### 3. Clean minimal subtitle  ·  engine: `clean`
- **Use / emotion:** trust, documentary, interviews, accessibility-first.
- **Avoid:** hype edits that need energy from type.
- **Type:** Satoshi 500 / Inter 600, 4.5–5.5% width, sentence case.
- **Layout:** lower third inside the safe zone; 1–2 lines, ≤ 32 chars per line.
- **Motion:** 100 ms fade in/out; no movement.
- **Emphasis:** none, or weight 700 on one word.
- **Sound:** none.
- **Cost:** lowest.
- **QC:** full sentences intact; speaker changes marked.
- **Mistakes:** stacking 3 lines; letting captions sit under platform UI.

### 4. Karaoke word-highlight (active word)
- **Use / emotion:** rhythm and momentum. Podcasts, storytime. Pulls the eye along at the speech rate.
- **Avoid:** emotional confessions (it feels gamified).
- **Type:** bold sans, 6–7% width, mixed case.
- **Layout:** 3–5 words per group; centre-lower.
- **Motion:** the group appears whole; the active word changes colour or a pill slides under it on each word start (word timestamps, offset −40 ms so the eye leads the ear).
- **Emphasis:** active-word colour plus a scale of 1.06.
- **Sound:** none.
- **Cost:** medium (per-word tweens).
- **QC:** highlight stays within ±1 frame of word onsets; no flicker on short words (merge words < 120 ms).
- **Mistakes:** highlight lagging the voice; neon colours that vibrate on the vectorscope.

### 5. Kinetic stack (typographic film)
- **Use / emotion:** manifesto, motivation, the core promise line. Type *is* the visual.
- **Avoid:** over b-roll that already carries meaning; more than 2 per video.
- **Type:** 2–3 weights of one family; size contrast ≥ 2.5:1 between lines.
- **Layout:** words build a stacked block; full-width, justified to the block.
- **Motion:** by word, not by character [4vLwhXY0ZRw]. Each line slides in 8–12 frames, expo.out, stagger by hierarchy [ZIa0s13_J8s]. Secondary motion: the whole block drifts in scale 1.00→1.03.
- **Emphasis:** the hero line is heaviest and largest.
- **Sound:** the soft typing/thud kit at −26 dB, *or* nothing under music. Never one sound per word.
- **Cost:** medium–high.
- **QC:** total on-screen time ≥ reading time + 30%.
- **Mistakes:** animating everything together; default easy-ease.

### 6. Text behind subject (depth caption)
- **Use / emotion:** cinematic "wow", depth, the brand word. One per video.
- **Avoid:** busy hair or fast motion (matte flicker); low light (noisy matte).
- **Type:** huge italic serif or condensed display, 25–40% height.
- **Layout:** behind the person matte (`viral.py` matte); the word partly occluded by the head and shoulders.
- **Motion:** 400–600 ms scale 1.08→1.0 plus opacity; hold ≥ 1.2 s.
- **Emphasis:** a single word.
- **Sound:** a low "thoom" or air swell on the land, aligned 1 frame after the visual.
- **Cost:** high (segmentation pass).
- **QC:** matte edge without halo; the word still readable when ≤ 30% is occluded.
- **Mistakes:** the occluded part hides the meaning (cover the end of the word, not the start).

### 7. Handwritten / annotation
- **Use / emotion:** personal, behind-the-scenes, notes, playful.
- **Avoid:** luxury, corporate.
- **Type:** marker or script font, 5–7%, plus drawn arrows and circles.
- **Layout:** next to the object it annotates.
- **Motion:** stroke-draw (stroke-dashoffset) 300–500 ms, power2.inOut.
- **Emphasis:** a circle or underline drawing on.
- **Sound:** a marker squeak or pencil scribble at −24 dB, timed to the stroke.
- **Cost:** medium.
- **QC:** annotations track the object or sit where it doesn't move.
- **Mistakes:** too many arrows; a script font at a small size.

### 8. Pop-number / data callout
- **Use / emotion:** proof and credibility. Prices, stats, "2 for free".
- **Avoid:** guesses (only real numbers from the script).
- **Type:** tabular numerals, heavy, 12–20% width for the number; a small label above or below.
- **Layout:** the side the subject isn't on (`side_x`); one number at a time.
- **Motion:** counter roll 400–700 ms, power2.out; land on a scale pulse 1.0→1.06→1.0.
- **Emphasis:** colour on the number only.
- **Sound:** a counter tick-roll ending on a soft "ding" or cash register, synced to the land frame.
- **Cost:** medium.
- **QC:** the number matches what is said; it lands before or as the word is spoken, never after.
- **Mistakes:** a counter that runs past the spoken moment; fake precision.

### 9. Lower-third / name tag
- **Use / emotion:** authority and context: who is speaking, where.
- **Avoid:** repeating it in a 30 s short (show it once).
- **Type:** name in 600–700 weight, 4.5%; role in 400, 3.2%.
- **Layout:** lower-left or lower-right third, above the platform UI.
- **Motion:** a line wipe (200 ms) then text up (250 ms), stagger 60 ms; out reversed after 3–4 s.
- **Sound:** a subtle UI swipe at −28 dB, or none.
- **Cost:** low.
- **QC:** inside the safe zone; spelling.
- **Mistakes:** an over-designed bug that competes with the face.

### 10. Cinematic subtitle / poetic line
- **Use / emotion:** emotional storytelling, documentary, luxury voice-over. Gravitas.
- **Avoid:** fast cuts; hype.
- **Type:** light serif or wide-tracked sans (tracking +8–15%), 4–5%, sentence or lower case.
- **Layout:** lower centre, or centred during a black/hold frame; 1 line.
- **Motion:** 500–800 ms fade, no movement; may cross-fade between lines.
- **Emphasis:** none (restraint *is* the style).
- **Sound:** none; let the room tone or music carry it.
- **Cost:** lowest.
- **QC:** the line stays up long enough (≥ 1.5 s or reading time + 0.5 s).
- **Mistakes:** pairing it with flashy transitions.

---

## Decision: which caption style (and whether to caption at all)
1. **Platform with sound-off viewing** (Reels/TikTok feed): caption the speech, always. **Brand film with no speech**: no captions; type only for the claim.
2. **Emotion:**
   - urgency/value → 1 or 8
   - premium → 2 or 10
   - trust → 3 or 9
   - rhythm → 4
   - manifesto → 5
   - wow moment → 6
   - personal → 7
3. **Per sentence** (typography intelligence): the default style for running speech, plus *one* upgrade for the sentence that carries the hook, number or payoff (6, 8 or 5). Never more than one upgrade per 8–10 s.
4. **Restraint audit:** if the frame already has a graphic, product card or busy b-roll, captions drop to style 3 or hide for that group. The user's own Aura preference: **keywords only, not full captions.**
