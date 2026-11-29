---
name: viral-edit
description: One-step "make this viral" edit. The user attaches a raw talking clip (the attachment button is the picker) and gets a finished, word-synced "dynamic reveal" edit within ~15 minutes: tightened pauses, huge italic serif words BEHIND the speaker (person matte), thin sans lead lines, counters, measure lines, a typing search bar, fanned product cards, rising charts, a cool cinematic grade, real synced SFX and a mastered mix. Use when the user says /viral-edit, "make this viral", "edit this like the Villa Surin / Instagram reference", "dynamic word reveal", "text behind me", or drops a raw clip and asks for the full edit fast.
---

# Viral Edit

Reference style: the Instagram "AI EDITS ARE TRASH… then Claude edited this" reel (Villa Surin). Its signature:
- **Reveals:** a thin sans lead line ("welcome to") plus a huge Boska-italic word with a blue gradient ("surin"), placed **behind** the speaker and 30–55% occluded by their body.
- **Counters:** gradient numerals that tick (4 → 6 bedrooms), sitting beside the speaker.
- **Measures:** a dimension line with a value ("20 · meter infinity pool").
- **A search bar** that types the place or brand name.
- **Photo cards** fanning out behind the speaker.
- **A cool blue-teal grade.**
- **Timing:** everything lands on the spoken word.

Engine: `python3 .claude/skills/viral-edit/scripts/viral.py`
Needs: the `reel-director` and `sfx-mastery` skills, HyperFrames (`~/.claude/skills/hyperframes`), ffmpeg, faster-whisper and mediapipe.

## The 15-minute run (follow in order, no questions unless the clip is unusable)
1. **Locate the clip.** Use the attachment path, or the newest video in the uploads folder.
2. **Prep** (≈3 min for 35 s):
   `python3 .claude/skills/viral-edit/scripts/viral.py prep RAW --job JOB --lang en [--vertical]`
   - Output keeps the source aspect. Use `--vertical` only if the user wants 9:16.
   - **Never crop without asking.** This user said "don't crop".
3. **Direct the beats (≈1 min, the creative step, done by you).** Read `JOB/transcript_timed.txt` and `JOB/beats.suggest.json`, then write `JOB/beats.json`:
   - **5–12 beats**, about one every 2.5–4 s. Leave the hook's first 1–2 s clean, or open on the strongest reveal.
   - **reveal**: the brand, a place, the emotional or key noun. Put the 2–3 lead words in `small` and the payoff word in `big`, lowercase.
   - **counter**: any number, quantity, price or step ("buy **1**", "**2** free", "until **3**"). `frm`→`to` ticks once per beat of the voice.
   - **measure**: a percentage, size or duration ("**50%** off every piece").
   - **search**: the URL, brand or place, typed as the CTA ("aura-miami.ca").
   - **cards**: product or place photos the user supplied, on the line that names them.
   - **chart**: growth, "rising", "higher", results.
   - Each beat's `at` = the word's start time from the transcript, in output seconds. `dur` = until the next idea, minimum 0.8 s.
4. **SFX:** call `download_sound_effect` fresh for this video:
   - whoosh: 93505bfe…, a841407e…
   - pop: 9da883ac…, 35bb8a01…
   - click: a10fb81a…, 19edc18a…
   - Use the IDs from `sfx-mastery/references/sfx-catalog.json`.
   - Save them as `JOB/sfx/whoosh0.mp3, whoosh1.mp3, pop0.mp3, pop1.mp3, click0.mp3, click1.mp3`. The renderer maps every beat event to these with rotation, pitch variation and the 1-frame-after rule.
5. **Render** (≈5–9 min):
   `python3 .claude/skills/viral-edit/scripts/viral.py render JOB --sfx JOB/sfx`
   It renders only the windows where graphics are on screen, then stacks: graded footage → behind layer → the person (matte) → front layer. It runs the vocal chain on the voice, mixes the SFX and masters to −14 LUFS.
6. **Review before sending:**
   - Pull 9–12 frames at the beats.
   - Check that every big word is 30–55% occluded (never fully hidden), and that counters sit beside the speaker.
   - Check that nothing important is under the platform UI (portrait: keep the bottom 35% clear of text).
   - Fix any issue with a single re-render.
7. **Send the file** and give a 3-line report: what's in it, the timings measured, and one suggested next tweak.

## Captions (optional; add `"captions"` to beats.json)
`"captions": {"style": "hormozi" | "luxe" | "clean", "emphasis": ["aura", "free"], "y": 0.8}`
- Numbers and money words highlight automatically. `emphasis` words get the accent.
- Captions skip moments when a reveal, counter or measure is on screen.
- The design rules and the reason behind each style: `references/caption-design.md`.
- Put a `cash*.mp3` in the sfx folder for ka-chings on money cards.
- This client chose **no captions, keywords only** for the offer reel. Ask before adding captions to his videos.

## Beat schema (`JOB/beats.json`)
```json
{"grade": "cool", "accent": ["#bfe0ff", "#4a86e8"],
 "beats": [
  {"type": "reveal",  "at": 6.72, "small": "co-founder of", "big": "aura miami", "dur": 2.0, "y": 0.40, "size": 17},
  {"type": "counter", "at": 12.06, "frm": 0, "to": 1, "small": "buy", "label": "t-shirt", "dur": 0.95, "x": 0.75},
  {"type": "measure", "at": 21.3, "value": "50%", "label": "off every piece", "dur": 1.5},
  {"type": "search",  "at": 30.7, "text": "aura-miami.ca", "dur": 1.9},
  {"type": "cards",   "at": 32.3, "imgs": ["imgs/a.png", "imgs/b.png"], "dur": 1.8, "w": 0.15},
  {"type": "chart",   "at": 25.0, "label": "sales", "points": [0.2, 0.4, 0.35, 0.7, 0.95], "dur": 2.0}
 ]}
```
- `y` and `x` are fractions of the frame. Counters and measures auto-place beside the speaker using the matte when `x` is omitted.
- `grade`: cool / warm / none. `accent`: the gradient for the big words and numbers. For a brand, take the colours from its palette.

## Measured on the Aura Miami clip (35 s, 1920×1080, 4-core cloud box)
- Prep: 2m49s.
- Full-length layer render: 14m53s, which is too slow. That's why the renderer now renders active windows only.
- Text-behind-subject verified on the frames: "aura miami", "lifetime", "family" and "nine to five" read through the head and shoulders.
- First-pass faults, now fixed:
  - counters centred behind the torso were invisible, so they're now auto side-placed
  - the cool grade crushed a dark hallway, so the gamma was raised to 1.12

## Taste rules
- Big words are lowercase italics. Lead lines are short (≤ 3 words). One idea on screen at a time.
- Numbers are the most retentive beat, so use every number the speaker says.
- The search bar is the CTA. Use it once, near the end.
- Keep the speaker's face clear. A big word may cross the head but never the eyes for more than a moment.
- Fonts: Boska Italic + Satoshi (Fontshare free licence, bundled in `assets/fonts`).
