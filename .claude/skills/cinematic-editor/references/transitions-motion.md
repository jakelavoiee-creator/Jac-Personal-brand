# Transitions and motion-design library

**Rule zero:** the best transition is usually a **cut**. A transition must be motivated by:
- movement in the shot, a change of place or time, a music event, or an emotional shift.

Effects habituate: one signature move per video, repeated at most 3 times.

**Engine:** `scripts/transitions.py` renders the ones marked ●:
- whip (4 directions), zoom_in, zoom_out, spin, glitch, flash, light_leak, shake
- each frame-accurate, with its own sound recipe and lead time (`SPECS`)

Everything else is done with ffmpeg in conform/edit, or as a HyperFrames scene (search the registry first).

**Cost key:**
- **L** = an ffmpeg filter, near real time
- **M** = per-frame compositing or a HyperFrames window
- **H** = segmentation, optical flow or a 3D pass

**Field order** for each technique:
- **Purpose → psychology**: why it works on the viewer
- **Use / avoid**
- **Execution**
- **Timing**
- **Sound**
- **Combine**
- **Mistakes**
- **Fast / HQ**: the quick version and the high-quality version
- **Cost**
- **QC**

## A. Cuts (no effect, all cost L)

### Straight cut
- **Purpose → psychology:** continuity; the brain accepts it as the blink [Murch].
- **Use / avoid:** default. Avoid nothing.
- **Execution:** on an action, a look or a sentence end.
- **Timing:** cut 2–4 frames *into* the motion.
- **Mistakes:** cutting on stillness for no reason.
- **QC:** no flash frames or one-frame orphans.

### J-cut
- **Purpose → psychology:** anticipation and urgency; pulls the viewer forward [eyH-a964kAs].
- **Use:** openings (sound before picture), scene changes, interviews.
- **Timing:** audio leads by 6–18 frames (fast) or 0.5–1.5 s (emotional).
- **Execution:** conform the EDL with the audio offset, or start a separate audio layer earlier.
- **QC:** no doubled words across the overlap.

### L-cut
- **Purpose → psychology:** lets emotion linger; reaction shots.
- **Use:** after a heavy line; endings.
- **Timing:** audio tails 0.5–2 s over the next picture.
- **Avoid:** when you want coldness. Then use **no** J/L cuts on purpose.

### Jump cut
- **Purpose → psychology:** energy, compression of time, honesty; a viewer-accepted short-form grammar.
- **Use:** talking heads (remove air).
- **Avoid:** emotional confession beats (keep the pause).
- **Execution:** `viral.py` `tighten_segments` (gap 0.40 s, pad 0.08 s).
- **Combine:** alternate scale 100 / 108–115% on alternating segments to hide the jump.
- **Mistakes:** identical framing jumps that look like errors.

### Match cut
- **Purpose → psychology:** links two ideas by shape, motion or position (metaphor).
- **Use:** transformation (before/after, product ↔ lifestyle).
- **Execution:** align the subject's position and direction across the cut (eye-trace).
- **Fast / HQ:** fast = cut on matching movement; HQ = scale and position both shots so the subject overlaps exactly.
- **QC:** with onion-skinning the two frames overlap.

### Smash cut
- **Purpose → psychology:** shock or comedy from contrast (loud → silent, calm → chaos).
- **Use:** punchlines, reality checks. At most 1–2 per video.
- **Sound:** a hard audio cut. **No riser** (it telegraphs the cut).
- **Mistakes:** using it without real contrast.

### Action cut / cut on motion
- **Purpose → psychology:** motion masks the cut; the brain follows the movement.
- **Timing:** cut at the middle of the action, continuing it in the next shot.

### Cutaway / reaction
- **Purpose → psychology:** amplifies impact through someone else's reaction; hides jumps.
- **Timing:** 0.8–1.5 s.

### Wide → Medium → Close sequence
- **Purpose → psychology:** clarity and escalation [J0ydlAqg6_8]. Reverse it to release or end.

## B. Camera-move transitions (●)

### ● Whip pan (left/right/up/down)
- **Purpose → psychology:** high energy; change of place; continuous momentum.
- **Use:** location or topic change; motivated by a real camera whip or a hand swipe.
- **Avoid:** calm or luxury pieces (use a slow push or a dissolve instead).
- **Execution:** 0.30 s directional motion blur (12–20 samples) with ease power4.in → out across the cut.
- **Timing:** the blur peak sits on the cut frame.
- **Sound:** `whoosh_short` with its peak on the blur frame (lead −0.10 s), −8 dB under VO.
- **Mistakes:** the whip direction fights the subject's motion.
- **Cost:** M.
- **QC:** no clean frames at the midpoint; the sound peak is within ±1 frame.

### ● Zoom-through (punch-in transition)
- **Purpose:** forward drive; "deeper into the idea".
- **Execution:** 0.40 s scale 1→2.2 with radial blur into the next shot starting at 1.6→1.
- **Sound:** `whoosh_zoom` (−0.18 s) plus `impact_low` on the land.
- **Avoid:** more than twice per video.
- **Cost:** M.

### ● Zoom-out
- **Purpose:** reveal and context; the "big picture".
- **Sound:** a softer whoosh.

### ● Spin / roll
- **Purpose:** disorientation, playful energy. Use rarely.
- **Mistakes:** spin on faces (nausea).
- **Cost:** M.

### Speed ramp
- **Purpose:** emphasis on a moment within continuous motion; scene change [lVYQkejspR8].
- **Execution:** ramp over 4–6 frames, end keyframes 1 frame before terminal velocity, add motion blur. The source should be 50–60 fps.
- **Fast / HQ:** fast = `setpts` segments with frame blending; HQ = `minterpolate` (cost H) or optical-flow retime.
- **Sound:** a riser into the ramp and a whoosh on the fast section. **Always** pair them.
- **QC:** no stutter (check the source fps; a 24p ramp judders).

### Push-in (slow, digital)
- **Purpose:** intimacy, gravity, focus on a line.
- **Execution:** 100→106–110% over 3–6 s, linear or sine.inOut, from a 4K source so the crop stays native. Punch-ins of 115–130% on beats for energy.
- **Mistakes:** pushing a 1080p source beyond ~110% (soft).

## C. Optical transitions

### Dissolve / cross-fade
- **Purpose:** time passing, gentle emotion, memory.
- **Use / avoid:** montages and emotional films. Avoid for hype and fast education.
- **Timing:** 12–24 frames (1 s+ for a dream feel).
- **Cost:** L (`xfade=fade`).

### Dip to black
- **Purpose:** an end of chapter, a breath, gravity.
- **Timing:** 6–12 frames down and up.
- **Sound:** pull the music down with it, or hold room tone.

### ● Flash / white dip
- **Purpose:** impact, memory flash, the "camera shutter" hook (the reel-director signature).
- **Timing:** 2–4 frames to white.
- **Sound:** a shutter/flash SFX with an audio vacuum just before.
- **Limit:** ≤ 3 flashes/s (WCAG). QC flags it.
- **Note:** the user removed the flash from the Aura edit. Don't default to it.

### ● Light leak
- **Purpose:** warmth, nostalgia, lifestyle, film feel.
- **Timing:** 0.5–0.8 s.
- **Sound:** an airy swell or none.
- **Cost:** M.

### ● Glitch
- **Purpose:** digital, tech, disruption, "error" moments.
- **Timing:** 0.25 s with RGB split and block shift.
- **Sound:** glitch SFX, synced.
- **Avoid:** luxury, emotional.

### Mask / wipe transitions (object passes the lens, a door, a body)
- **Purpose:** seamless in-camera feel.
- **Execution:** cut on the frame where the foreground object fills the frame. HQ = a roto/matte wipe (cost H).
- **Sound:** a whoosh matched to the object's speed.

### Morph / match-dissolve
- **Purpose:** transformation.
- **Execution:** align, then a 10–16-frame dissolve. HQ = optical-flow morph (cost H).

### ● Impact shake
- **Purpose:** physical hit, emphasis on a drop.
- **Timing:** 4–8 frames, amplitude 1–2% of width, exponential decay.
- **Sound:** a low impact or sub hit 1 frame after the visual.

## D. Motion design for graphics (from motion and typography sources plus HyperFrames motion.md)
- **Easing:** fast-out/slow-in (expo.out, power3.out) for entrances; power2.in for exits; back.out(1.6–2.2) only for playful pops. Never default linear or ease-in-out on UI [ZIa0s13_J8s].
- **Durations:**
  - micro UI 120–200 ms
  - card or popup 250–400 ms
  - title 400–700 ms
  - hold ≥ reading time + 0.3 s
  - exits ≈ 60–70% of the entrance
- **Hierarchy stagger:** primary element first, secondaries 60–120 ms later, never all together.
- **Secondary motion:** a slow parent drift or scale (1.00→1.03 over the shot) gives life. The HyperFrames "generated tell" warning is about endless floating; keep drift subtle and bounded.
- **Texture:** grain or paper texture at 3–6% on flat graphics so they sit in the footage.
- **Motion blur:** on anything moving > 1/10 of the frame per frame.
- **Product popups (Aura):** a card scales 0.85→1 with back.out(1.8) over 320 ms, a "FREE" stamp lands 120 ms after the card settles (rotate −8°→−4°, scale 1.4→1), and an optional second card fans in 90 ms later.
  - **Sound:** a pop on the card's settle frame and a stamp thud on the stamp land (see the sound-for-animation skill).
  - **Placement:** the side away from the face, inside action-safe.
- **Kinetic type:** animate by word; one hero word per sentence.

## E. Choosing (decision tree)
1. Is there a cut problem (a jump, a mismatch)? → solve it with coverage first: a cutaway, a punch-in, or a J/L cut.
2. What does the moment mean?
   - continuity → straight cut
   - time passing → dissolve
   - shock → smash cut
   - change of place → whip or mask wipe
   - deeper → push-in or zoom-through
   - memory → flash or light leak
   - end of chapter → dip to black
3. Does the style allow it?
   - luxury/emotional → cut, dissolve, slow push only
   - hype/fast viral → whip, zoom, ramp, shake
   - documentary → cuts, J/L, dips
4. Does the music support it? Land transitions on downbeats or phrase starts, or deliberately 1–2 frames off for a human feel.
5. Count signature effects used so far. If one is already at 3, use a cut.
