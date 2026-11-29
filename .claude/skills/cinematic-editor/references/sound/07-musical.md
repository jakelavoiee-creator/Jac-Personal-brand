# 07 · Musical sound design and music editing

**What research says about music and emotion:** mode mainly drives **valence** (major ≈ positive, minor ≈ negative) and tempo mainly drives **arousal** (faster ≈ more energy). The effects are strongest when they agree: major + fast = happy and energetic; minor + slow = sad and calm. Tempo's effect on valence is weaker and less consistent (reviews in PMC and Frontiers; see the research library). Use this as a starting map, not a law. Context and the footage change the meaning (Chion: empathetic vs anempathetic music).

## Music selection
1. **Pick by target emotion, not by subject** (Clmzy's 7 emotional categories; HyperFrames: search "by feel and tempo"). Write the brief first, e.g. "tense minimal pulse building to a bright drop, 120 bpm".
2. **Energy curve:** the track must have the shape the story needs (intro → build → peak → resolve). Cut the track to fit the story, not the reverse.
3. **Enter at a strong bar**, never on a quiet intro. End on a bar line with a short fade or a reverb tail.
4. **Change music when the story changes chapter** (Clmzy rule 8; retention breakdown: song stems for topic changes).
5. **Lyrics fight the voice.** Use instrumental tracks under speech, or duck the vocal stem.

## Editing around music
- **Cut on the beat; change the layout on the bar** (HyperFrames). Frames per beat = fps × 60 / BPM. Compute each beat from its index, never by repeated addition (it drifts).
- **Cuts follow motion, not drums,** when motion matters more than rhythm.
- **Duck under the voice:** −22 to −26 dB under speech, ducked a further 3–4 dB while talking; **EQ-scoop 500 Hz–3 kHz** instead of only turning it down (Gavin Herman, Jason Cooper).
- **Drop the music 1–2 times per video** on punchlines or key statements (short-form guides); the return lands harder.
- **Seamless entry:** reverse the first downbeat as a riser into the track (Herman Huang, Gavin Herman). **Seamless exit:** cut just before the next beat and let a reverb tail ring.
- **Section transitions:** cut from the end of one section to the start of another on a downbeat; bridge with a reverse cymbal or a whoosh tail.

---

### Musical impact
- **What:** a full-band hit or downbeat.
- **Purpose:** to mark a story beat with the music itself.
- **Use:** align a picture event to an existing hit in the track rather than adding an SFX. **Pro:** search the track's beats with `npx hyperframes beats` or `sfx.py analyze`.

### Piano accent
- **What:** a single note or chord.
- **Purpose:** an emotional underline. **Emotion:** tenderness, reflection, sadness (minor), hope (major).
- **Use:** vulnerable lines, a quiet reveal. **Avoid:** hype. **Level:** −16 dB, with reverb.

### Orchestral hit
- **Purpose:** epic punctuation. **Emotion:** triumph, drama. **Use:** a title, a victory beat. **Avoid:** the intimate register.

### Drop
- **What:** the beat or bass returning after a build.
- **Purpose:** release, peak energy. **Use:** reveal moments, montage starts. **Pro:** silence or a filter for 0.3–1 s right before the drop.

### Cymbal swell
- **Purpose:** a lift into a section. **Use:** into a title or chorus. **Level:** −14 dB.

### Percussion and rhythmic accents
- **Purpose:** to drive cuts, a cadence for lists. **Use:** a tom or clap on each list item. **Avoid:** fighting the track's own groove.

### Pulse
- **What:** a steady synth or bass pulse.
- **Purpose:** forward momentum without melody. **Emotion:** determination, tension. **Use:** explainers, process montages, under a voiceover. **Level:** −22 dB.

### Bass
- **What:** sub or bass swells.
- **Purpose:** weight and energy. **Use:** under the hook. **Caution:** test on a phone; add harmonics.

### Emotional swell
- **What:** strings or pads rising.
- **Purpose:** to lift the emotional peak. **Use:** the climax of a story or a motivational turn. **Pro:** pull all SFX out under the swell; let it breathe.

---

## Emotion → music brief cheat-sheet
| Emotion | Mode / tempo | Texture | Edit behaviour |
|---|---|---|---|
| Confidence / authority | minor or modal, 85–100 bpm | deep bass, sparse drums | cut on bars, few accents |
| Excitement / hype | major, 120–140 bpm | punchy drums, synth | cut on beats, drops on payoffs |
| Luxury | minor 7ths or jazz, 90–118 bpm | deep house, warm bass, air | slow cuts, long holds |
| Inspiration | major, 70–100 → swell | piano + strings building | progressive tightening |
| Sadness / vulnerability | minor, 60–80 bpm | piano, sparse | long holds, music dips under key lines |
| Suspense / mystery | minor or atonal, slow or no beat | drone, pulses | silence before reveals |
| Humour | major, bouncy, staccato | pizzicato, ukulele, or anempathetic | timing gaps, scratch stops |
| Calm / wellness | major, 60–80 bpm | pads, nature | dissolves, minimal SFX |
