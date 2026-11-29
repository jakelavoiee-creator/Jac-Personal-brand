---
name: sfx-mastery
description: Professional sound-effects design for short-form and talking-head video. Picks real licensed SFX (Epidemic Sound via the Higgsfield connector) for every visual event, aligns each sound's transient or peak to the exact frame, sets levels against the voice, layers, pitch-varies repeats, and verifies sync. Use whenever a video needs sound effects, a re-sound, "add SFX", "sound design", "make the animations feel alive", "the sounds feel cheap/fake", whooshes, pops, hits, risers, or when building any edit with reel-director.
---

# SFX Mastery

Sound is half of the perceived quality of an edit ("50% of a video's impact", Clmzy). The job is not to add noise; it is to give every **meaningful** visual event a physical, believable sound that sits **under** the voice.

Engine: `python3 .claude/skills/sfx-mastery/scripts/sfx.py`
Catalog: `references/sfx-catalog.json` (curated Epidemic Sound IDs, 21 categories)
Sources: `references/sources.md` (what each studied video taught, with timestamps)

## The hierarchy (never break it)
1. **Dialogue** is king. Every SFX sits under the voice.
2. **Music** carries emotion and momentum.
3. **SFX** are accents: tactile feedback that guides attention without stealing it.
(Skymography 02:05; Clmzy; Let's Talk Sound Design.)

## Event → sound map (what to reach for)
| Visual event | Sound (catalog key) | Anchor | Gain vs voice peak |
|---|---|---|---|
| Fast cut, snap zoom, whip, fast slide | `whoosh_short` / `whoosh_zoom` | **peak** on the frame of maximum motion blur | −14 to −18 dB |
| Slow pan, big rotation, scale move | `whoosh_medium` (deep) | peak at mid-move; the sound **starts 3–6 frames before** the motion | −14 dB |
| Card / sticker / pop-up appears | `pop` (glass, plop) | peak on the frame it first reaches 100% scale | −10 to −12 dB |
| Text appears (keyword lead-in, UI) | `click` / soft `pop` | onset on the **first visible frame** | −18 to −20 dB |
| Stamp / slam / object hits a surface | `stamp` + quiet `impact_low` | onset on the frame the motion **stops** | −4 dB and −15 dB |
| Price, discount, money, sale | `cash` (ka-ching) | peak on the word or number landing | −9 dB |
| Big reveal or payoff | `riser_short` → `impact_low` / `braam_drop` | the riser **ends** 1 frame before the hit; the hit's onset is on the reveal frame | riser −14, hit −10 |
| Drawing a line or highlight | marker or highlighter scribble | spans the stroke | −16 dB |
| Screenshot or photo reveal | `shutter` (+ `camera_flash`) | onset on the reveal frame | −8 dB |
| Number counter rolling | `typing` (fast), cash printer | spans the roll | −16 dB |
| Glitch, error, malfunction | `glitch` | onset on the first glitch frame | −10 dB |
| Blooper, record stop, "wait what" | `record_scratch` | onset on the freeze or cut | −8 dB |
| Notification or comment pop-ups | `notification` | onset per pop | −14 dB |
| Product, fabric, garment moment | `cloth` swish | under the move | −16 dB |

## The rules (with where they came from)
0. **Hits land 1 frame AFTER their picture** (HyperFrames `sound.md`, measured on their launch films: light arrives before sound, so an early sound feels wrong sooner than a late one). Pops, stamps, impacts and ka-chings: `t` = event frame + 1/fps. Whooshes peak on the fastest frame. Risers crest 1 frame **before** the impact (Clmzy).
0b. **Master for social: −16 to −14 LUFS integrated, true peak ≤ −1 dBTP.** `sfx.py mix` masters to −15 by default (two-pass loudnorm). Each hit sits 3–6 dB over the music bed. A bed with most of its energy under 150 Hz plays as nothing on a phone speaker.
0c. **Rotate 2–3 takes of any repeated sound.** The same whoosh on every cut is "the most common tell" (HyperFrames). Use the riser-into-impact **once** per film, on the payoff.
1. **Align the anchor, not the file start.** A whoosh's loudest point must sit on the peak-motion-blur frame (Joseph 05:06–05:13). Clicks, pops and impacts align their **onset**. Risers align their **end**. Real files carry silence and build-up: the reference whoosh peaks 511 ms in, so dropping it "at the cut" makes it half a second late. `sfx.py analyze` measures this for you.
2. **Never let a meaningful movement happen silently** (Clmzy rule 1), but **not every jump cut needs a sound**. In the reference reel only 38–56% of edits carried a hit; the rest stay clean. Sound the moves the viewer *should* notice.
3. **Layer 2–5 sounds for big moments**, not one (Skymography; Let's Talk Sound Design, which goes up to 10). Example: whoosh + pop for a card, stamp + low impact for a slam, riser + boom + click for a reveal. Supporting layers sit −5, −8 and −10 dB under the lead layer.
4. **Vary repeats.** Pitch ±1–3 semitones on every repeat of the same sound (`pitch` in the cue), and alternate between catalog alternates. Identical repeats read as cheap (Skymography 14:48).
5. **Speed up short percussive sounds** (e.g. clicks at 2× = `speed: 2`) to tighten them to the frame (Skymography 12:26).
6. **Keep air off the voice.** Use a high-shelf cut (`hishelf: -6`) on wind or whoosh layers that fight sibilance (Skymography 09:56).
7. **Split whooshes by velocity:** fast for snaps, deep/slow for pans (Clmzy).
8. **Silence is a sound.** Kill music and SFX for ~1 s before a narrative pivot, then re-enter on a hit (Clmzy 24:26; the reference reel's "vacuum" before the flash).
9. **Ambience at −18 to −24 dB** under the voice grounds a dry room (Clmzy step 4). Use it sparingly on talking heads; it suits b-roll worlds.
10. **The mute-music test:** with the music muted, the edit should still feel finished, with no dead gaps between sounds (Let's Talk Sound Design rule 3).
11. **Match texture to the asset:** marker squeak for drawn lines, shutter for screenshots, cash printer for money (Clmzy rule 6). The client's offer reel used ka-ching on "half the price".
12. **Whoosh across the cut:** let the tail bleed into the incoming shot so two setups feel like one motion. **Impact transient on frame 1 of the incoming shot**, and cut the music and riser dead on that frame for a full stop (Tim Runia).
13. **Double riser:** a rumbling sub riser under a bright cymbal riser gives weight plus presence (Tim Runia).
14. **Music bed:** −22 to −26 dB under speech, ducked a further 3–4 dB while talking, lifted ~4 dB on pure b-roll. UI SFX at −12 to −15 dB (Jason Cooper).
15. **Work in passes, music last** ($100K commercial breakdown): mute the music and ask "what is the sound of this shot?". Then go ambience → dialogue (trim noises, fill gaps with room tone) → SFX → music. Music lulls you into thinking the sound design is finished when it isn't.
16. **Carve a pocket instead of only ducking** (Herman Huang, Gavin Herman): EQ-scoop or de-ess the *music* around 500 Hz–3 kHz under the voice.
17. **Genre-matched packs:** streetwear and commercial promos get sleek cinematic transitions, not raw gritty beat hits (Herman Huang). **Match the sound's weight to the motion's scale:** a broad whoosh for full-screen moves, a crisp swish for small details (Kristina, animation SFX).
18. **Music entries and exits:** a reversed downbeat as the riser into a song; exit by cutting before the next beat and letting a reverb tail ring (Herman Huang, Gavin Herman). Cut the music dead on 1–2 punchlines per video (short-form guides).
19. **Budget:** at most ~1 accent per 0.25 s and at most 2 simultaneous layers on a talking head, unless it's a designed hero moment.

## Workflow
1. **List the events** from the edit plan (`*.plan.json` from reel-director, the graphics JSON, transition times). Each event has a time and a type.
2. **Pick sounds from the catalog.** If the catalog lacks one, search with `search_sound_effects` (natural language: character + use, e.g. "marker pen scribble on paper short").
3. **Licence rule:** call `download_sound_effect` **fresh for each video** (one download covers one track in one video; never reuse a previous video's file). Fetch each URL with curl into a per-video folder. The host `pdn.epidemicsound.com` must be allowed in the environment.
4. `sfx.py analyze dl/*.mp3` to see each file's onset, peak and end.
5. **Write the cue sheet** (see the docstring in `sfx.py`): `t` = the event frame in output seconds, an `anchor` per the table, `gain`, a `pitch` for variants, and `trim`/`fade` for long tails.
6. `sfx.py mix cues.json --voice voice.wav --video picture.mp4 --out final.mp4`
7. **Verify:**
   - measure one hero sync: the audio transient time against the frame where the motion ends. It must be within 1 frame (33 ms at 30 fps).
   - look at a spectrogram of the busiest 5 s to check the voice band stays clear.
   - listen with the music muted.
8. **Report** using Affirm → Delta → Lock. Offer louder or quieter as a single next delta.

## Client note (Aura Miami / Jake)
He rejected the procedurally generated tones (v1–v7: "remove every sfx sound"). Only use real library sounds for him, start sparse, and let him dial up.
