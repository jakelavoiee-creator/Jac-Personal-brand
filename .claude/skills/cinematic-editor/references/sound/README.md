# Sound Design Encyclopedia: index and conventions

| File | Family |
|---|---|
| `01-whooshes-movement.md` | whooshes, swishes, pass-bys, sweeps, suction, zooms |
| `02-impacts.md` | booms, hits, punches, thuds, slams, sub drops, stingers, layered impacts |
| `03-risers-tension.md` | risers, reverse cymbals, crescendos, heartbeats, ticking, drones, reverse impacts |
| `04-ambience.md` | room tone, wind, rain, city, nature, crowd, interiors, beds |
| `05-foley.md` | footsteps, cloth, handling, keys, doors, typing, paper, glass, liquid |
| `06-digital-ui.md` | glitches, static, stutters, rewinds, scratches, notifications, UI, pops, clicks |
| `07-musical.md` | musical impacts, piano accents, orchestral hits, drops, swells, pulses |
| `08-silence-contrast.md` | silence, dropouts, sudden cuts, isolated dialogue, breath, loud/quiet contrast |

## Conventions used in every entry (they map 1:1 onto `scripts/sfx.py` cue fields)
- **Level** = the sound's peak relative to the *voice's speech peak*, in dB (`gain`). −6 is "clearly heard", −12 "felt", −18 "subliminal", −24 "texture".
- **Anchor** is the point of the sound placed on the picture event (`anchor`):
  - `onset` = the first transient (clicks, hits, foley contacts)
  - `peak` = the loudest point (whooshes, swells)
  - `end` = the last audible moment (risers that must end on a hit)
- **Timing** is given relative to the visual event: `+1f` = one frame after the picture (the default for hits; light reaches us before sound, so an early sound feels wrong sooner than a late one), and `−0.3 s` = before.
- **Catalog** names the key in `assets/sfx-catalog.json` (Epidemic Sound IDs; download fresh for each video), or a search phrase for `search_sound_effects`.
- The emotional and psychological claims are craft knowledge, attributed in `../research-library.md`. Where research is thin, the entry says so.

## The grammar that ties every family together
1. **Every sound needs a cause on screen** (a cut, a move, an object, a word) or a story reason (silence, a drone under dread). No cause, no sound.
2. **Hierarchy:** dialogue > music > SFX. SFX are accents; the voice is never masked.
3. **Motion → sound mapping:**
   - anticipation → riser or swell that **ends** on the impact
   - action → whoosh **peak** on the fastest frame
   - contact → hit **onset** +1 frame
   - settle → the tail, trimmed to the motion's rest
4. **Frequency layering** (SHAPE "Amplify"): low (<250 Hz, weight) + mid (250 Hz–2 kHz, body) + high (>2 kHz, air or snap). One layer sounds thin; three sound designed. `layer3: true` in a cue builds this automatically.
5. **Density:** at most about 2½ elements of one family at once (Murch); at most 2 overlapping accents on a talking head; about 1 accent per 0.25 s at most.
6. **Rotate 2–3 takes of any repeated sound**, and pitch ±1–3 semitones. The same whoosh on every cut is the #1 tell of an amateur edit.
7. **Restraint by genre:** luxury, fashion and documentary use a few sounds well. Hype and education use more, but every one still has a cause.
8. **Silence is an instrument.** The quietest moment before a payoff is what makes the payoff loud.
9. **Master for social:** −14 LUFS integrated, true peak ≤ −1 dBTP. Check on a phone speaker: anything that lives only below 150 Hz disappears there.

## Choosing quickly (decision tree)
- Did something **move**? Fast → whoosh_short (peak on the blur frame). Slow or big → whoosh_medium or deep (start 3–6 frames early).
- Did something **land or appear**? Small UI → pop or click (+1f). Physical → foley or thud. Big statement → impact (+1f, once or twice per film).
- Is a **reveal coming**? → a riser ending 1 frame before the reveal, or a silence of 0.4–1 s before it.
- Is the **place** unconvincing or dry? → ambience at −18 to −24 dB, carved out of the 80 Hz–12 kHz voice band.
- Is it **funny or broken**? → a record scratch, glitch or freeze, sparingly.
- Is it the **emotional peak**? → consider removing sound rather than adding it.
