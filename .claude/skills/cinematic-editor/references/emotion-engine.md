# Emotion & storytelling engine

**How it works:** the brief names one *primary* emotion and at most one *secondary* (≤ 30%). Look up both in `presets/emotions.json` (this table). Where they conflict, the primary wins on pacing and music, and the secondary may colour the grade or sound accents. Every choice still passes the decision rule in SKILL.md.

Average shot length (ASL) is a target range for short-form; the beat map (music.py) and the transcript decide exact cut points.

| emotion | ASL s | cutting | music | sound | colour presets | captions | motion | framing | silence | transitions |
|---|---|---|---|---|---|---|---|---|---|---|
| **awe** | 3–6 | long holds, slow reveals, W>M>C reversed (close to wide) | major/lydian, slow build, wide pads, 60-80 BPM | deep low swell, wind/room expanding, one silence before the reveal | cinematic_storytelling, travel | 10 | slow push or pull-out reveal, no graphics | extreme wide, low angle | 0.5-1 s before the reveal | cut, slow dissolve |
| **inspiration** | 1.5–3 | escalating pace toward payoff | major, rising, 100-128 BPM, drums enter at the turn | riser into payoff, impact on the key line | motivational, warm_cinematic | 5, 1 | push-ins on key lines, kinetic stack for the thesis | CU on face, hero low angle | dropout on the core line | cut, zoom-through once |
| **motivation** | 0.8–2 | hard cuts on beats, montage of effort | minor-to-major, 120-140 BPM, drums | impacts, breaths, footsteps foley | motivational, dark_cinematic | 1, 5 | speed ramps, shakes on hits | CU/ECU action details | one beat before the drop | whip, ramp, smash |
| **urgency** | 0.5–1.5 | fast, J-cuts, tight jump cuts | ostinato, 130-160 BPM or ticking pulse | clock tick, risers, sub pulses | social_vibrant, clean_modern | 1, 8 | quick pops, counters | CU, handheld | none (relentless) or a single hard stop | J-cut, whip |
| **curiosity** | 1.2–2.5 | withhold the answer, open loops, cut away before reveal | sparse plucks, suspended chords | UI ticks, question 'hmm' stingers, low drone | clean_modern, cool_cinematic | 1, 7 | blurred/censored payoff, zoom to detail | detail inserts, partial reveals | pause before answer | cut, mask wipe |
| **suspense** | 2–5 | slow, lingering, delayed reaction | low drones, minor, heartbeat pulse | riser that does NOT resolve, room tone up, foley close | dark_cinematic, cool_cinematic | 10 | slow push-in | tight CU, negative space | long (1-1.5 s) before the hit | cut, smash cut on release |
| **tension** | 1–3 | irregular rhythm, cut slightly early | dissonant, unresolved | sub drones, tight foley, breath | dark_cinematic, teal_orange | 3 | handheld micro-shake | off-balance composition | drop music under the key line | no J/L for coldness |
| **surprise** | 1–2 | setup steady, then smash cut | cut out on reveal | vacuum then impact/sting | social_vibrant | 8, 6 | snap zoom | reaction CU | 0.3-0.6 s vacuum | smash, flash (<=1) |
| **humor** | 0.8–2 | timing on the beat AFTER the line; reaction cutaways | playful pizzicato or abrupt stop | record scratch, comedic pops (sparingly), awkward room tone | social_vibrant, clean_modern | 1, 7 | snap zoom on reaction | CU reactions | awkward pause held 0.5-1 s | smash cut |
| **joy** | 1–2.5 | on-beat montage | major, 110-128 BPM, claps | laughter, ambience of people | social_vibrant, warm_cinematic | 4, 2 | bouncy pops back.out | mid shots, people together | rare | cut, light leak |
| **nostalgia** | 2.5–5 | dissolves, L-cuts | soft piano/tape, lo-fi, 70-90 BPM | vinyl crackle/tape hiss low, distant ambience | vintage, film_emulation, warm_cinematic | 10, 7 | gentle drift, light leaks, grain | soft focus, backlight | ambience only moments | dissolve, light leak |
| **sadness** | 3–7 | long takes, L-cuts, keep breaths | minor, sparse piano/strings, 60-75 BPM | reduced ambience, isolated dialogue, no SFX | emotional_storytelling, cool_cinematic | 10 | none or very slow push | wide with negative space or tight CU | generous | cut, dip to black |
| **loneliness** | 3–6 | hold on empty frames, delayed cuts | single instrument, reverb, or none | low-passed distant city, wind, footsteps echo | cool_cinematic, dark_cinematic | 10 | static locked-off | extreme wide, small figure, back to camera | long ambience-only | cut, dissolve |
| **hope** | 2–4 | slow then opening up | minor-to-major lift, piano to strings | breath in, light airy swells | warm_cinematic, dreamy_ethereal | 10, 2 | pull-out reveal, rising tilt | light sources, sunrise, eye-level | before the lift | dissolve into light |
| **trust** | 2.5–5 | calm, eye-contact holds | warm, simple, unobtrusive | clean dialogue, room tone | personal_brand, documentary, clean_modern | 3, 9 | minimal | MCU eye-level, steady | natural pauses kept | cut |
| **authority** | 2–4 | decisive cuts on sentence ends | low strings or minimal pulse | clean dialogue, subtle low hits on claims | clean_modern, dark_cinematic | 3, 8, 9 | restrained, precise data callouts | MCU, slight low angle, symmetrical | beat after big claims | cut |
| **luxury** | 2–4.5 | unhurried, cut 1-2 frames after downbeat | minimal deep house/ambient/strings, 100-118 BPM | tactile foley: fabric, glass, metal clicks; airy room | luxury_lifestyle, fashion, architecture | 2, 10 | slow push, macro detail, no gimmicks | detail macro, symmetry, negative space | selective | cut, dissolve, slow push |
| **desire** | 1.5–3 | detail inserts, rhythmic | sensual groove, low end | close foley, breath, fabric | fashion, nightlife, teal_orange | 2 | slow-mo, speed ramp into details | ECU details, shallow depth | rare | ramp, match cut |
| **confidence** | 1.2–2.5 | clean jump cuts, punch-ins on claims | mid-tempo groove 95-115 BPM | subtle hits on statements | personal_brand, clean_modern | 1, 2 | punch-ins 108-115% | MCU direct to lens | beat after punchline | cut, whip once |
| **calm** | 3–8 | minimal | ambient, 60-80 BPM or none | nature/room ambience | dreamy_ethereal, clean_modern | 10, 3 | static or slow drift | wide, balanced | ambience-led | dissolve |
| **fear** | 0.8–4 | irregular: long dread holds then fast bursts | atonal drones, sub | sub hits, reversed sounds, heartbeat | dark_cinematic, cool_cinematic | 10 | handheld, creeping push | obscured, off-axis | hold before scare | smash cut |
| **anger** | 0.5–1.5 | aggressive jump cuts | distorted, driving | impacts, distortion | dark_cinematic, teal_orange | 1 | shake, snap zooms | tight CU | sudden stop | smash, glitch |
| **pride** | 2–4 | build to hero moment | anthemic swell | crowd/applause swell, impact on reveal | warm_cinematic, motivational | 5, 10 | slow-mo hero, push-in | low angle hero, wide reveal | before the reveal | cut, flash(<=1) |
| **intimacy** | 2.5–5 | close, gentle, L-cuts | soft acoustic or none | breath, close dialogue, small foley | emotional_storytelling, warm_cinematic | 10, 3 | handheld soft | CU, shallow focus | keep breaths | cut, dissolve |
| **playfulness** | 0.7–1.8 | snappy, on beats, reaction gags | bouncy, 110-130 BPM | pops, boings (sparingly), whooshes | social_vibrant | 7, 4, 1 | back.out pops, stickers, wiggles | mixed, dutch angles ok | comic pauses | whip, spin, glitch |

## Story structures (pick one in the brief)
- **Hook → Stakes → Escalation → Twist → Payoff** (uGx4CzoHQpI): education, motivation, product reveal. Payoff in the last 25%; the hook *sells the ending*.
- **Problem → Agitation → Solution → Proof → CTA**: offers and product ads (Aura '2 for free'). Proof = number callout or product popup; CTA in the final 2–3 s, on screen above the UI safe zone.
- **Before → Turning point → After**: transformation, fashion, fitness. Match cut at the turn.
- **Cold open (in medias res) → Rewind → Catch up → Resolve**: documentary, story time.
- **Mood loop (no narrative)**: luxury montage, travel. Structure is the music: intro → build → drop → outro; images escalate in scale or intimacy; end on the strongest image, ideally loopable to the first frame.

## Emotional curve rules
- Short-form still needs a *shape*: start at 70% intensity (hook), dip to give contrast, end at 100% at the payoff. A flat 100% feels like noise.
- One peak per 15–20 s; mark it with the strongest tool you have (silence + reveal, music drop, hero shot). Everything else stays smaller so the peak reads.
- Retention beats (a change of picture, sound or text) every 2–4 s in fast styles, 4–8 s in luxury/emotional. A beat can be a cut, a push, a caption, a sound, or a deliberate silence.
- Sincerity beats spectacle: on the most honest line, remove things (music dropout, no captions upgrade, hold the face).

## Brief → plan mapping (what cine planning writes into plans/edit_plan.json)
`emotion` → ASL target, music brief (mode, BPM, instrumentation), colour preset candidates (validated by `color.py analyze` against the footage requirements), caption style + allowed upgrades, transition whitelist, silence moments (count 1–3), SFX density cap (luxury ≤ 1 per 4 s, hype ≤ 1 per 1.5 s).
