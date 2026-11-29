# Reference breakdown: "J'arrête le hockey" (4:55, 720×1280, 24 fps, French)

A creator's origin story. He goes from a hockey goalie who quit, to the mines, to video work, and back to the ice. Everything below was measured from the file, using frames, ORB-based zoom tracking, luma per frame, onset and spectral SFX detection, and a Whisper transcript. Times are `m:ss.ss`. Items marked *(inference)* are interpretation, not measurement.

## 1. The North Star
**"Cinematic documentary told by a guy in his living room."** The tone is intimate, self-aware and funny in the first 10 seconds, and earnest by the end. Craft stays invisible: every effect serves a word he says.

## 2. The set (A-roll): one camera, one look
- **Angle:** a static high wide-angle camera, mounted at about ceiling height in the corner and tilted roughly 35° down. You see the full body, head to shoes. The lens is ultra-wide with mild barrel distortion.
- **Staging:** he stands on a **red rug** (a "hello" mat) in the lower 40% of the frame. Behind him are a ficus, red/white Bauhaus prints and a desk with a red monitor, so the palette is **red / white / green**. He holds a lav mic transmitter in his hand on purpose: it reads as "behind the scenes" and stays honest.
- **Grade:** neutral-cool, slight contrast lift, and a **heavy oval vignette** that darkens the floor corners roughly 50%.
- **Wardrobe:** the same grey sweater and black AFTERALL cap from start to finish. That continuity lets him jump-cut anywhere.

## 3. Camera language (digital, all done in post on the one wide shot)
| Move | Measured | When it's used |
|---|---|---|
| **Snap punch-in**, wide → medium | 1-frame scale jump of +25–40% | Every 1–3 sentences, on the cut. The framing alternates and never repeats twice in a row. |
| **Eased push** | 8 frames (333 ms), +40% total, centre drifts toward the face (0:02.96–0:03.33) | On a reveal or a change of tone. About 1 in 5 framing changes. |
| **Eased pull-out** | 4–11 frames, −14% to −37% (0:10.33, 1:19.0) | Releasing a beat, on "All right" or the end of a thought |
| **Tight punch** | +56% to +94% (3:38.3, 3:19.1) | Emotional peaks ("je suis heureux") |
| **Shrink to card** | Video scaled to ~60% inside black (4:01) | "Pour ceux qui me connaissent…", an aside to the audience |
| **Alt angle** | A closer, lower second camera (3:39–3:45) | Only at the emotional climax, so the novelty lands where it matters |
| **Clone comp** | Two takes of him in the same shot (0:01–0:10) | The cold-open blooper, where he argues with himself |

**Pacing:** 127 edits in 4:55, which is **25.8 edits/min**. The median shot is **1.52 s** (p25 1.0 s, p75 2.56 s). Density per 30 s goes 4 → 12 → 17 → 12 → 18 → 17 → 16 → 10 → 14 → 7. It is slow in the cold open, fastest in the montage stretches (1:00, 2:00–2:30), and slows again for the emotional climax (3:30) and the ending (4:30).

## 4. The hook, frame by frame (0:00–0:18)
| Time | Picture | Sound |
|---|---|---|
| 0:00–0:10.5 | **Cold-open blooper.** Clone comp: one him coaches the other ("C'est quoi faut que je dise là?" … "C'est même pas vrai. On s'en fout, c'est un hook"). Eased push +40% at 0:02.96. | Dry room tone, no music. A whoosh (5–10 kHz noise band) rides the push at 0:02.7–3.0. |
| 0:10.1–0:10.5 | Eased pull-out −14%, +1° rotation, "All right." | Soft swoosh |
| 0:11.9 | "J'arrête" pops in top-left above his head (Inter-style heavy sans, white) | |
| 0:12.3 | "le" pops under it | |
| 0:12.35–0:12.65 | "**hockey**" rises from chest height with vertical motion blur and lands huge across his chest | |
| 0:12.62 | **Snap punch-in** (~+30%) plus **brightness +20%** | **Audio vacuum begins**: the room drops to near silence for ~0.5 s |
| **0:13.08 / 13.17 / 13.25 / 13.33** | **White body-silhouette strobe** on alternate frames (4 hits in 250 ms). Each hit is slightly bigger and offset, like a camera-flash afterimage. | **Shutter + impact at 0:13.15–13.21.** It is the loudest transient in the whole video (+53 dB high band, +12 dB sub). |
| 0:13.38 | **Hard cut back to wide** (−26%), and normal captions resume | **The music bed drops in** (sub-bass rises from 8 → 17 dB) |
| 0:13.4–0:18 | "C'est exactement ce que je me suis dit en 2018 après m'avoir fait scorer 9 buts" | Music under the voice |
| 0:16.4 | Green-screen comp: him standing in front of the actual game footage, with a scoreboard lower-third | Low boom at 0:17.3 |
| 0:22–0:24 | **Comment flood:** ~12 real comment screenshots pop in around him | Pops/glitches |

**Why it works** *(inference)*: the blooper buys trust ("I know this is a hook"). He then delivers the hook anyway, at full production value. The silence before the flash makes the shutter hit feel twice as loud. The cut back to wide plus the music drop marks the start of the story.

## 5. Sound design rules (measured)
- **Big visual events always carry a sound.** Every eased push, flash and strobe, and every hard cut into a major B-roll beat, has a detectable hit. Across all 127 edits, **38% have a detected transient within ±3 frames and 56% within ±6**. The rest are plain jump cuts, or soft SFX the detector can't separate from the voice. Push-ins get a whoosh (rising noise band) and pull-outs a reversed swoosh. B-roll entries get a low boom or a click, and flashes get a shutter plus a boom.
- **Music is an emotion fader, not wallpaper.** Sub-bass energy shows the bed is:
  - **off** in the cold open (0:00–0:13)
  - **in** from the flash
  - **ducked** for the mom's interview (0:25–0:45)
  - **full** through the rise (0:45–1:55)
  - **pulled to near nothing at the failure**: "9-0" at 1:58, then 1:55–2:15 runs on sub ~8 dB
  - **back** for the pandemic/video discovery (2:15)
  - **gone** at the emotional peak (3:40, sub 3.6 dB, just his voice)
  - **swelling** into the finale (4:45+, sub 22 dB)
- **The failure beat gets the biggest hit after the hook.** At 1:58.7 ("9-0") there is a −10% zoom, a ghost double-exposure of him, a scoreboard graphic, a whoosh and a boom together (+41 high / +16 sub), and then the music cuts.

## 6. Captions and text
- **Body captions:** 1–3 words per card, white bold geometric sans (Inter/SF-style), roughly 3.4% of frame height. **Centred at 71% of frame height** (lower third, over the rug), with no box, just a soft shadow. Cards switch on word boundaries, with no karaoke highlight. Punctuation is kept ("Pas vraiment.").
- **Hook / keyword titles:** big heavy sans at 2–3× the caption size, placed in the negative space around his head. Words appear in sequence, and the payoff word rises with motion blur.
- **List titles:** at 4:37 "Hockey · Vidéo · Réseaux" float around him one by one as he names them.
- **Data overlays:** scoreboard lower-thirds, the FaceTime-style PiP of his mother (rounded rect at ~65% width, upper-centre), and comment screenshots.
- **End card:** black screen with small text, "Si t'es rendu jusqu'ici t'es un 🐐 / Merci :)". It rewards the people who watched to the end.

## 7. B-roll language
- **Literal illustration:** whatever word he says, the next 0.5–1.5 s shows it. "Je dormais" = a Snapchat of him asleep at 11:31. "Mangeais" = practice. "Éponge" = a sponge PNG pops in at his feet. "Fortnite" = him composited into Fortnite. "Mines" = helmet-cam selfies underground.
- **Archival texture:** childhood photos and old phone video at their native quality and aspect ratio, with no upscaling shame.
- **Montage cadence:** in the success stretch (2:36–3:17) the B-roll comes back-to-back at 1–1.5 s each, cut on the beat.
- **The A-roll is home base:** he always returns to the rug between B-roll runs, so the viewer never gets lost.

## 8. Story structure (the part to steal)
1. **Cold open, meta and humble** (0:00–0:10). He shows the seams.
2. **Hook, a shocking statement plus the flash** (0:11–0:13). "J'arrête le hockey."
3. **Recontextualise** (0:13–0:18). "That's what I told myself in 2018." The hook was true, but in the past.
4. **Social proof and an open loop** (0:18–0:25). "You asked me…" plus the comment flood. "Can I play for the Canadiens?" "Not really."
5. **Hand-off to a guest voice** (0:25–0:45). Mom tells the childhood part: a warmer voice and a change of texture.
6. **Rise** (0:45–1:10). Ranks, school, M17/M18 title cards.
7. **Struggle** (1:10–1:55). Injury, the night shifts, the sponge in the skate.
8. **Rock bottom** (1:58). "9-0. Le hockey, c'était fini." Hit, then silence.
9. **Wilderness** (2:00–2:25). The mines, 350 feet underground, while his friends live their best life.
10. **Discovery** (2:25–3:05). Pandemic, YouTube, video, first contracts. Fast montage, music up.
11. **"But something was missing"** (3:05–3:20). The turn.
12. **Return and emotional peak** (3:20–3:58). A Christmas tournament, parents in the stands, "crime, je suis heureux." Alt angle, music out.
13. **Obsession** (4:00–4:30). Re-equipped, films every game.
14. **Synthesis** (4:30–4:40). "Hockey · Vidéo · Réseaux," all his passions together.
15. **Callback to the hook** (4:40–4:48). "In 2018 I thought I'd played my last game. Turns out I can't wait for my next one."
16. **Walk-off and reward card** (4:48–4:55).

The **hook gets paid off in the last 15 seconds**. That loop is what makes the viewer stay.
