# Animation and transitions: the theory behind the rules

This is the "why" behind `transitions` and `sound-for-animation`. Numbers are defaults. A reference the client gave, or a moment that breaks a rule on purpose, wins.

## 1. The 12 principles (Thomas & Johnston, *The Illusion of Life*, 1981), applied to motion graphics
| Principle | What it means for a card, title or cut |
|---|---|
| Squash & stretch | Mass and elasticity. A card that overshoots to 105% and settles reads as having weight. Opacity and colour never bounce. |
| Anticipation | A small counter-move or a held beat before the action: a 0.3–0.75 s hold before the payoff, a riser, the vacuum before the flash. |
| Staging | One idea per moment. Only one element moves at a time; the eye must know where to look (Murch's eye-trace). |
| Straight-ahead vs pose-to-pose | Motion design is pose-to-pose: define the key states, and let easing make the in-betweens. |
| Follow-through & overlapping action | Parts settle at different times: the card lands, then its stamp, then the label. Stagger overlaps (start the next at 30–50% of the previous). |
| Slow in / slow out (easing) | Nothing in the real world starts or stops instantly. Arrivals use long ease-outs; exits accelerate out. |
| Arcs | Natural moves curve: a slight rotation plus translation (card −12° → final) reads more organic than a straight slide. |
| Secondary action | A small supporting move (shadow lift, sticker shake) that never competes with the main one. |
| Timing | Frames per action defines weight and mood: light/fast = 6–10 frames, heavy/grand = 18–30 frames at 30 fps. |
| Exaggeration | Push a little past real (back.out overshoot 1.6–2.2), but match the brand. Luxury wants restraint (damping 0.7–0.85). |
| Solid drawing | For graphics: consistent depth cues, with shadows that agree on one light direction. |
| Appeal | Clear shapes, generous spacing, one accent colour with meaning. |

## 2. Measured motion craft (HeyGen HyperFrames `motion.md`, measured frame by frame on their launch films)
- **A fast move takes 0.3–0.6 s**, with motion blur peaking on its fastest frame: 6–12 px on text-sized elements, 15–20 px full-frame. One move is one tween.
- **Ease by role:**
  - arrival: long tail (`expo.out`, `power4.out`)
  - camera move or colour flood: both ways (`power2.inOut`)
  - zoom-through or exit: accelerate (`power3.in`)
  - The same `power2.out` 0.5 s on everything "makes a film feel generated".
- **Springs by damping:** 1.0 never bounces, 0.7–0.85 premium, 0.4–0.6 playful, < 0.3 cartoon. Nearest built-ins: `back.out(1.4)`, `elastic.out(1, 0.5)`.
- **Exits are 40–50% shorter than entrances.** Overlap the next element at 30–50% of the previous. Stagger: letters 1 frame apart, words 60–120 ms, list items 40–80 ms.
- **Holds:** a line must stay up for about 0.5 s + 0.3 s per word; the film's last line at least 2 s; a one- or two-word chapter line 0.4 s. A landed title is **dead still**.
- **Title size** 4–9% of frame height. Quiet lines 2.5–4% against hero words that fill 60–90% of the width. One accent word.
- **Rhythm:** montages cut every 0.13–0.8 s; talking-head shots average 1.8–3 s with motion inside them. Hold 0.3–0.75 s before a payoff.
- **Generated-looking defaults to avoid:**
  - floating, breathing or pulsing loops on titles
  - titles that keep moving after they land
  - slow creeping scales
  - bounce on UI
  - every element fading and sliding up
  - every scene entering the same way

## 3. The cut (Walter Murch, *In the Blink of an Eye*)
**Rule of Six**, in priority order: emotion 51%, story 23%, rhythm 10%, eye-trace 7%, 2D plane 5%, 3D space 4%. Never give up emotion for story.
- **Eye-trace:** place the incoming point of interest where the eye already is. A product card should appear where the speaker is gesturing or looking.
- **Cut at the fastest frame** of a move, with matching direction and speed on both sides (HyperFrames). Mirror the ease across the seam: `power3.in` out, `power3.out` in.
Sources: [UT Austin: Rule of Six](https://wikis.utexas.edu/display/rtf318/Murch%27s+Rule+of+Six), [No Film School](https://nofilmschool.com/2016/11/6-rules-good-cutting-according-oscar-winning-editor-walter-murch), [StudioBinder](https://studiobinder.com/blog/walter-murch-rule-of-six)

## 4. Transition grammar: every transition needs a cause
Use 3–5 kinds per film, each caused by something on screen. At most a third of the seams between beats are hard cuts, and worlds never crossfade (HyperFrames). The measured builds:
- **Zoom through an object:** track to it with blur (0.6 s), then it scales 8% → 250% of frame in 0.35 s with a strong ease-in; its fill becomes the next frame.
- **Object becomes the world:** a card grows past the frame in 0.65 s with ease-in-out; its surroundings blur ~15 px and fade in 0.3 s.
- **Whip:** a 0.13–0.3 s smear; the arriving element lands blurred and sharpens in ~0.13 s.
- **Dip cut:** the outgoing frame darkens ~40% for 3 frames, then a hard cut, so the cut reads as meant.
- **Blur swap:** out = opacity → 0 with ~8 px blur in 0.13–0.2 s; in = blur → 0 in 0.13 s.
- **Match cut / J- and L-cuts:**
  - match cut: carry a shape, motion or sound across the seam
  - J-cut: the next shot's audio starts before its picture, pulling the viewer forward
  - L-cut: the previous audio continues over the new picture, carrying emotion across
  - A sound bridge (music or a whoosh tail across the cut, per Tim Runia) makes two setups one motion.
- **Smash cut:** a riser into hard silence, or loud into quiet. The contrast is the effect.

## 4b. Craft notes from the studied tutorials
- **Squash on impact:** move the anchor point to the contact edge before scaling, so text squashes into the surface it hits (Daniel Batal, motion titles).
- **Blend modes** (screen, linear light) integrate overlays with the footage instead of pasting them on top (Daniel Batal).
- **Film for the edit:** the speaker can "act" to text or effects that will be added later, e.g. pointing at where a card will land (Daniel Batal). Brief the client on this before the shoot.
- **Gaze continuity:** the speaker's eye-line must not jump across cuts (retention-editing breakdown).
- **Guide the eye:** never leave a static image. Use a highlight, blur, hue shift or slow push to direct focus (retention-editing breakdown).
- **Invisible is the goal:** "if you don't notice the transition, the editor did a good job" (finzar, 1.4M views).

## 5. Motion + sound = emotion (the combined grammar)
| Emotion wanted | Motion | Sound |
|---|---|---|
| Premium / confident | slow-in arrivals (0.45–0.6 s), damping ~0.8, dead-still holds | airy whoosh, glass pop, restraint, a music bed with space |
| Energy / hype | 0.25–0.35 s moves, cuts on the beat, overshoot 1.8–2.2 | short bright swishes, clicks on cuts, risers into hits |
| Proof / value | the object lands and is marked (stamp, check, counter) | a physical "proof" sound: stamp, ka-ching, typing counter |
| Tension → release | a hold or slow push, then a fast payoff | riser or vacuum, then an impact landing 1 frame after the picture |
| Humour / authenticity (bloopers) | hard cuts, freeze or zoom on the reaction | record scratch, dead air, comedic timing (hold 6–10 frames before the cut) |

## 6. Applied to Aura Miami (luxury streetwear, Miami)
- Motion register: **premium**. back.out(1.6–1.8) on cards (not elastic), titles land and hold dead still, exits fast and clean.
- One transition family: hard cuts within takes; a dip cut or blur swap between takes; zoom-through only for the CTA.
- The offer is a proof sequence: card → stamp → label, staggered, so the eye reads BUY → FREE.
