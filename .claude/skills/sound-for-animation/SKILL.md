---
name: sound-for-animation
description: Make every animation (pop-ups, cards, stamps, kinetic titles, zooms, counters, transitions) sound physically "glued" to its motion, using frame-accurate sync derived from the animation's own easing curve. Use when adding or fixing sound on motion graphics, text animations, product popups, UI mockups or transitions, or when sound "feels late", "floaty", "disconnected", "cheap" or "out of sync".
---

# Sound for Animation

A sound feels glued to motion when **its energy peak lands where the motion's energy changes**. Motion has three phases, and sound mirrors them:

| Motion phase | What the eye sees | What the ear needs | Sound anchor |
|---|---|---|---|
| **Anticipation** | wind-up, pre-move, held pause | rising energy | riser or reverse swell that **ends** on the impact frame (peak 1 frame before, Clmzy) |
| **Action** | fastest movement, motion blur | air moving | whoosh **peak** on the frame of maximum velocity / blur (Joseph 05:06) |
| **Impact / settle** | the object stops, lands or slams | contact | pop, click, thud or hit **onset** on the first frame of contact |
| **Follow-through** | overshoot, wobble, settle | tail | the natural decay of the hit; trim or fade so it ends as the motion rests |

## Find the sync frame from the easing curve (don't guess)
Animations in `reel-director` and `transitions` are defined by easing, so compute the frame:
- **Ease-out-back pop** (cards, badges; `overshoot()`, 0.26 s): scale first reaches 100% at about **45–50% of the duration**, then overshoots. The pop's peak goes there (≈ in + 0.12 s), and the whoosh peaks just before it (in + 0.06 s).
- **Slam** (stamp from 2.3× → 1× in 0.12 s, ease-out): contact is the **end** of the move, in + 0.12 s. Put the thud's onset there; the screen shake starts on the same frame.
- **Rise with blur** (keyword big word, 0.28 s ease-out): fastest at the **start**, so the whoosh peaks at in + 0.10–0.14 s. The word "lands" at the end with no extra hit unless it's the payoff.
- **Text appear** (head words, 0.12 s): a soft click onset on the **first visible frame**.
- **Cut-centred transitions** (whip, zoom-through): blur peaks **on the cut**, so the whoosh peak goes on the cut. Use `transitions.SPECS`, which already stores the offsets.
- **Counter / typewriter:** a continuous texture across the roll, plus one click per character for slow typing.
- **Exit animations:** quieter than entrances (−6 dB) or silent. The viewer's attention has already moved on.

Always verify by measurement, not by ear alone. Find the audio transient in the mix and the frame where the motion stops (e.g. the area of the red stamp pixels stops shrinking). The gap must be ≤ 1 frame. On the Aura offer reel the stamp was measured at 13.562 s audio vs 13.567 s visual (5 ms).

## Reference motion specs (Jason Cooper / Claude Code + Resolve workflow)
- HUD / panel pop-up: scale 0 → 1.05 → 1.0 in ~10 frames (exponential overshoot). UI click or digital pop at −12 to −15 dB vs dialogue.
- Title / chapter card: letters scale 0.85 → 1.0 with a slight vertical drift and glow/blur clearing over 8–12 frames. Pair with a low boom or sub thud plus an airy whoosh.
- Whooshes for UI moves start **2 frames before** the movement begins; other SFX sit on the impact frame or 1–2 frames early for build-ups.
- Stylised 2D graphics at **12 fps** inside a 24/30 fps timeline give a hand-made, paper-cutout feel.

## Character matching
- **Size → pitch/weight:** small UI elements get high, short, glassy pops. Big cards and products get rounder pops plus a whoosh. Hero reveals get a sub hit.
- **Material → texture:** paper/stamp gets a dry thud; glass UI a click; fabric a cloth swish; money a ka-ching; screens a glitch or click.
- **Speed → whoosh type:** fast snaps get a short bright swish (0.3–0.6 s); slow moves a deep long whoosh that starts 3–6 frames early.
- **Repetition → variation:** pitch ±1–3 semitones per repeat, alternate between 2–3 sounds, and keep the same family so it feels designed.

## Density and space
- About 1 accent per 0.25 s at most. When two events land within 3 frames, keep one sound (the heavier) or layer them deliberately.
- Leave the voice band clear: accents −10 to −20 dB under the voice peak, whooshes high-shelved.
- Before a payoff, **remove sound** (a ~0.4–1 s dip), so the hit lands into silence.

## Workflow
1. Export the animation timeline (graphics JSON + plan JSON) and list the events with their easing type.
2. Compute each sync frame with the rules above. Write cues with `anchor` = onset / peak / end.
3. Mix with `sfx-mastery/scripts/sfx.py` (it aligns the anchor sample to the cue time).
4. Measure one hero sync per type and fix any offset > 1 frame before delivering.
