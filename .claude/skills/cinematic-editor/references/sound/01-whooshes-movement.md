# 01 · Whooshes and movement

**How whooshes work with picture:** a whoosh is the sound of air displaced by something fast, so it belongs to **velocity**, not to the cut itself.
- Its loudest point goes on the frame with the most motion blur (Joseph, short-form sound design; Gavin Herman "Place").
- Camera moves get a whoosh sized to the move.
- Transitions get a whoosh whose tail bleeds into the incoming shot, joining two setups into one motion (Tim Runia).
- Text animations get a short swish only when the text **travels**. A fade gets nothing.
- Object movement: match the size and speed of the object.
- Speed ramps: the whoosh peaks at the ramp's fastest point.
- Hard cuts with no motion get **no** whoosh. Use a click or nothing.

Fields per entry:
- **Use**: when to use it
- **Avoid**: when not to
- **Place / Time / Level**: placement, timing and level
- **Pairs**: visual / transition / caption pairings
- **Ex**: example scenario
- **Mistake**: common mistake
- **Pro**: professional technique

---

### Soft whoosh
- **What:** a gentle, airy, low-transient breath of air, 0.3–0.8 s.
- **Purpose:** to signal movement without drawing attention to it.
- **Emotion:** calm, premium, smooth. **Psych:** registers as continuity rather than event; the viewer feels flow, not an edit.
- **Use:** slow push-ins, luxury card reveals, a title floating in, blur swaps. **Avoid:** fast cuts (feels late and mushy), comedy beats.
- **Place:** peak at mid-move. **Time:** the sound starts 3–6 frames before the motion. **Level:** −16 to −22 dB, high-shelf −3 dB.
- **Pairs:** a slow scale-in (power2.inOut) / blur swap or dissolve-free cut / per-word blur-in captions (luxe).
- **Ex:** a fashion card drifting into frame over a model walking.
- **Mistake:** too loud, so it reads as wind noise. **Pro:** layer it under a soft cloth swish for fashion; it feels tactile.
- **Catalog:** `whoosh_medium` (Designed, Whoosh, Medium Transition), `whoosh_tech` softened −4 dB.

### Heavy whoosh
- **What:** a deep, low-mid, weighty pass, often with sub content, 0.5–1.5 s.
- **Purpose:** to give mass to big moves.
- **Emotion:** power, scale, gravity. **Psych:** low frequencies read as large and close objects (an ecological cue).
- **Use:** big zoom-throughs, a full-screen card or product slamming in, a scene change into a reveal. **Avoid:** small UI elements, intimate or vulnerable moments.
- **Place:** peak on the fastest frame. **Time:** start 6–10 frames early. **Level:** −12 to −16 dB.
- **Pairs:** zoom-through, object-becomes-world / zoom_in transition / a punch caption slamming in.
- **Ex:** a product hero shot zooming through into the price card.
- **Mistake:** stacking it with an impact on every cut, which tires the ear. **Pro:** pitch it −2 st, or add the SHAPE low layer for a cinema feel.
- **Catalog:** search "deep heavy whoosh cinematic pass"; `whoosh_impact`.

### Fast whoosh / swish
- **What:** a bright, short (0.15–0.4 s) high-mid swish.
- **Purpose:** energy and speed.
- **Emotion:** excitement, snappiness. **Psych:** short transients raise perceived tempo.
- **Use:** snap zooms, fast slides, list-item entrances, punch-ins in hype edits. **Avoid:** luxury restraint, sad beats.
- **Place:** peak on the blur frame. **Time:** start 2–4 frames early. **Level:** −14 to −20 dB.
- **Pairs:** snap zoom 1.0→1.35 / whip, slide / pop-scale captions (hormozi).
- **Ex:** "3 tips" list beats in an educational reel.
- **Mistake:** the same file on every punch-in. **Pro:** rotate 2–3 takes, pitch ±1–2 st.
- **Catalog:** `whoosh_short` (Swish Short Bright Fast Flyby; Tonal Flyby).

### Slow whoosh
- **What:** a long (0.8–2 s) evolving air movement.
- **Purpose:** to carry long camera moves and drone shots.
- **Emotion:** awe, spaciousness. **Psych:** sustained sound extends perceived duration and smoothness.
- **Use:** aerial reveals, slow pans, opening establishing shots. **Avoid:** talking-head jump cuts.
- **Place:** swell across the move. **Time:** start with the move, peak at its fastest point. **Level:** −18 to −24 dB, under music.
- **Pairs:** an orbit or slow push / light leak / a whole-line blur-in title.
- **Ex:** a villa drone reveal under "welcome to".
- **Mistake:** fighting the music's melody. **Pro:** EQ-scoop 500 Hz–3 kHz if a voice is present.
- **Catalog:** search "slow airy wind whoosh long cinematic".

### Whip whoosh
- **What:** an extremely short (0.1–0.25 s), sharp swish.
- **Purpose:** to sell whip pans and sudden entrances.
- **Emotion:** surprise, comedic speed. **Psych:** the brain fuses it with the smear (synchresis), so the cut becomes invisible.
- **Use:** whip-pan transitions, off-screen entrances, comedic snaps. **Avoid:** dialogue-heavy intimate scenes.
- **Place:** peak exactly on the cut frame. **Time:** −2 to −3 frames. **Level:** −8 to −14 dB.
- **Pairs:** directional blur / whip_left/right (0.30 s) / a slide-in from the matching side.
- **Ex:** a location change between two outfits.
- **Mistake:** no motion blur in the picture, so the sound feels fake. **Pro:** pan the whoosh in the direction of travel.
- **Catalog:** `whoosh_short` (Flanging), `whoosh_zoom`.

### Reverse whoosh (suck-in)
- **What:** a whoosh played backwards, growing into a sudden stop.
- **Purpose:** to pull into a moment or reveal.
- **Emotion:** anticipation, a "sucked in" feeling. **Psych:** an unnatural envelope (rising, then a hard stop) signals that something is about to happen.
- **Use:** before a hard cut to a reveal, before a punch caption, into a freeze frame. **Avoid:** as an exit.
- **Place:** its **end** on the reveal frame (anchor `end`). **Time:** 0.3–0.8 s long. **Level:** −12 to −18 dB.
- **Pairs:** a punch-in or freeze / smash cut / a punch caption appearing on the stop.
- **Ex:** "and the price is…" [reverse whoosh] PRICE.
- **Mistake:** letting it overlap the reveal's impact. It should end before or on the impact. **Pro:** create one by reversing any whoosh (Gavin Herman, Herman Huang).
- **Catalog:** `whoosh_zoom` (Deep Reversed), or reverse `whoosh_medium`.

### Pass-by (flyby)
- **What:** a Doppler-style approach-and-depart sound.
- **Purpose:** an object crossing the frame.
- **Emotion:** speed, dynamism. **Psych:** pitch drop on departure = the motion is real (Doppler cue).
- **Use:** cars, people running past camera, objects thrown across the frame. **Avoid:** static subjects.
- **Place:** peak where the object is nearest the camera. **Level:** −12 to −18 dB, panned with the motion.
- **Pairs:** lateral subject motion / match-cut on movement / a horizontal kinetic slide.
- **Ex:** a runner crosses the lens; cut on the blur.
- **Mistake:** a mono pass-by on a clear left-to-right move. **Pro:** keyframe the pan from −100 to +100 (Gavin Herman).
- **Catalog:** `whoosh_short` (Bright Fast Flyby), search "car pass by".

### Sweep / noise sweep
- **What:** a filtered noise moving up or down in pitch.
- **Purpose:** an energy shift or a section change.
- **Emotion:** lift (upward) or drop (downward). **Psych:** a rising spectrum creates arousal; a falling one releases it.
- **Use:** chapter changes, before a beat drop, into a b-roll montage. **Avoid:** under dense dialogue.
- **Place:** the upward sweep ends at the section start. **Level:** −16 to −22 dB.
- **Pairs:** a colour flood or grade change / dip cut, zoom-through / a chapter title.
- **Ex:** a "Part 2" card in an explainer.
- **Mistake:** a sweep on every section. **Pro:** pair it with a 1-frame filter (low-pass) on the music, then release.
- **Catalog:** search "noise sweep riser short".

### Air movement / wind gust
- **What:** an organic gust or breath.
- **Purpose:** to make movement feel environmental rather than designed.
- **Emotion:** natural, open. **Use:** outdoor transitions, fabric movement, hair flips. **Avoid:** indoor UI.
- **Level:** −18 to −24 dB. **Pairs:** a slow push, cloth in motion.
- **Mistake:** competing with the room tone. **Pro:** high-shelf −6 dB above 6 kHz.
- **Catalog:** search "wind gust short whoosh".

### Suction / vacuum
- **What:** an inward rush that ends abruptly.
- **Purpose:** an object disappearing into a point, or a dramatic pause.
- **Emotion:** tension, comedic "gulp". **Use:** an element shrinking away, the moment before silence. **Avoid:** regular exits.
- **Place:** end on the vanish frame. **Level:** −14 dB.
- **Pairs:** scale to 0 with power3.in / iris close / a word vanishing.
- **Catalog:** search "suction whoosh reverse vacuum".

### Directional movement (panned)
- **What:** any whoosh with stereo motion that follows the screen direction.
- **Purpose:** spatial truth.
- **Emotion:** immersion. **Psych:** the auditory location matches the visual location, which strengthens synchresis.
- **Use:** horizontal slides, cards entering from one side. **Avoid:** in mono delivery (most phones play near-mono; keep it subtle).
- **Pro:** never pan fully hard; 60–70% is enough.

### Zoom whoosh
- **What:** a whoosh with a pitch or brightness rise toward the zoom's peak.
- **Purpose:** to sell digital punch-ins and zoom transitions.
- **Emotion:** focus, emphasis, "look at this". **Use:** zoom-through transitions, emphasis punch-ins, about 1 in 5 framing changes. **Avoid:** every punch-in (it becomes a tic).
- **Place:** peak on the fastest frame of the zoom. **Time:** −4 to −6 frames. **Level:** −14 to −20 dB.
- **Pairs:** an eased push (8 frames, +40%) / zoom_in or zoom_out / a punch caption.
- **Catalog:** `whoosh_zoom` (Fast Close Airy Zoom 01).
