# 06 · Digital, glitch and UI effects

**Why they work:** the brain is tuned to notice **novel and unexpected** stimuli (the orienting response; Sokolov). A glitch or a notification is a small "something changed" signal that recaptures drifting attention, which is a **pattern interrupt**. It **habituates fast**: the same interrupt repeated loses its effect (Wikipedia, *Orienting reflex*). Attention captured must be paid off immediately with content, or it turns into a skip. Use interrupts as punctuation, not wallpaper.

---

### Glitch
- **What:** short (0.1–0.5 s) digital distortion bursts.
- **Purpose:** malfunction, tech, a "wait…" moment. **Emotion:** surprise, unease, edgy energy.
- **Use:** tech or AI topics, a blooper → real-take transition, before/after reveals. **Avoid:** luxury, wellness, grief.
- **Place:** onset on the first glitch frame (−1 to 0f). **Level:** −10 to −14 dB.
- **Pairs:** an RGB split or slice offset / the glitch transition (0.25 s) / a glitched word swap.
- **Catalog:** `glitch`.

### Digital distortion / bitcrush
- **Purpose:** corruption, "system failure". **Use:** under a glitch visual, or a voice briefly bitcrushed for comedy. **Avoid:** for more than 0.5 s.

### Static / white noise
- **Purpose:** an analog break, TV off, a memory. **Emotion:** nostalgia (VHS), interruption. **Use:** retro edits, channel-flip transitions. **Level:** −16 dB.

### Stutter
- **What:** a repeated audio slice (2–4 repeats).
- **Purpose:** emphasis or comedic hesitation. **Use:** "and… and… AND"; a repeated word for emphasis. **Avoid:** serious emotion.

### Rewind
- **What:** a tape rewind sound.
- **Purpose:** going back in time or a replay. **Emotion:** playful, nostalgic. **Use:** "let me show you that again", flashbacks. **Pairs:** reversed picture at 2–4×.

### Record scratch
- **Purpose:** an abrupt stop of the music or a narrative interruption ("yep, that's me"). **Emotion:** comedy, surprise.
- **Use:** bloopers, the freeze-frame "you're probably wondering how I got here". **Avoid:** more than once per video, and luxury unless it's a deliberate blooper beat.
- **Place:** onset on the freeze or cut frame; the music stops on the same frame. **Catalog:** `record_scratch`.

### Notification
- **Purpose:** messages, social proof, alerts. **Emotion:** curiosity, FOMO.
- **Use:** comment or DM pop-ups, "my phone blew up". **Level:** −14 dB, one per pop, rotating 2 tones. **Catalog:** `notification`.

### UI sounds (clicks, toggles, swipes)
- **Purpose:** to make interface animations tactile. **Use:** screen recordings, mock UI (a search bar, buttons), app demos (LangEase: every UI action sounded). **Avoid:** UI sounds on non-UI elements.
- **Level:** −18 to −24 dB; click +1f.

### Error sound
- **Purpose:** a mistake, "don't do this". **Emotion:** negative surprise, humour. **Use:** a "wrong way" example, myth-busting. **Avoid:** overuse; it reads as cheesy.

### Pop
- **What:** a short bubbly or glass pop.
- **Purpose:** an element appearing (cards, badges, stickers, emojis). **Emotion:** light, satisfying.
- **Use:** badge, chip or card landings (HyperFrames: "a badge, chip or number landing"). **Avoid:** text that simply fades in.
- **Place:** `peak` on the frame the element first reaches 100% scale (in a back.out pop at 0.26–0.45 s, about 45–50% of the duration), +1f. **Level:** −10 to −14 dB.
- **Mistake:** one pop file for every element. **Pro:** rotate takes; small elements get higher pitch.
- **Catalog:** `pop` (Glass Pops, Plop Clean).

### Click (digital)
- **Purpose:** text-appear accents, cut accents in a montage.
- **Use:** the first frame of a text pop (a spacebar click; Clmzy), the cadence of fast montage cuts (Tim Runia). **Level:** −18 to −22 dB.

### Beep
- **Purpose:** a scan, confirmation, censoring. **Use:** a counter tick, a progress bar's completion, bleeping a swear word. **Avoid:** cheap-sounding sine beeps; use designed UI beeps.

### Glitch transition (sound + picture)
- **Recipe:** a glitch hit onset −0.04 s before the cut, with the RGB split and slice offsets peaking on the cut frames (0.25 s).
- **Use:** tech topics, a hard topic switch, blooper → take. **Avoid:** more than 2 per minute.
