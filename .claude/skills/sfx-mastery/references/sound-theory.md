# Sound design: the theory behind the rules

This is the "why" behind sfx-mastery. Read it when a choice is not obvious from the event → sound table.
Verified concepts are cited. Craft practice that comes from the studied tutorials is attributed in `sources.md`.

## 1. What sound does to a picture (Michel Chion, *Audio-Vision*, 1990/1994)
- **Added value:** sound changes what we believe we *saw*. The audience credits the image for an impression the sound created. Use it to make a card feel heavy (a low thud) or a price feel like money (ka-ching), without changing a pixel.
- **Synchresis:** the irresistible weld between a sound and a visual event that happen at the same moment, even if they're unrelated. This is why exact sync matters more than finding the literally "right" sound: a rubber stamp on a digital sticker reads as real because it is in sync.
- **Empathetic vs anempathetic:** sound can express the scene's emotion (empathetic), or stay indifferent to it (anempathetic) and heighten it by contrast. Use anempathy for irony and cool: e.g. relaxed music under a hectic blooper.
- **On-screen / off-screen / non-diegetic:** a sound's source can be visible, implied off-screen, or outside the story world (whooshes, risers). Short-form uses mostly non-diegetic "graphic" sound. A little diegetic texture (room tone, cloth) keeps it grounded.
Sources: [Chion glossary (U. Picardie)](https://pedag.u-picardie.fr/moodle/upjv/mod/resource/view.php?id=194982), [Audio-Vision excerpt (CUNY)](https://span2910.commons.gc.cuny.edu/wp-content/blogs.dir/8374/files/2019/08/Chion_Michel_Audio-Vision-edited.pdf), [eContact: synchresis](https://econtact.ca/19_2/basanta_synchresis.html), [FilmSound.org](https://filmsound.org/when_picture_and_sound_merge)

## 2. How much sound at once (Walter Murch)
- **Encoded ↔ embodied spectrum:** speech is encoded (a code that must be decoded) and music is embodied (felt directly). Sound effects sit between them. Encoded sound needs the centre and the clarity; embodied sound is malleable and can be spread or pushed back. So the voice stays centred and dry, and the SFX and music move around it.
- **Rule of two-and-a-half:** for both density and clarity, no more than about 2½ simultaneous elements from any one family (e.g. footsteps, whooshes). On a talking head that means at most 2 accents overlapping, and never a third whoosh.
- **Rule of Six (for the cut, and where sound helps it):** emotion 51%, story 23%, rhythm 10%, eye-trace 7%, 2D plane 5%, 3D space 4%. Never give up emotion for story. Sound is the cheapest way to fix the emotion of a cut.
Sources: [Web of Stories: Murch](https://www.webofstories.com/play/56543), [Rules and Anarchy](https://wrightonfilm.com/2010/10/28/rules-and-anarchy/), [NPR/TPR interview](https://www.tpr.org/2005-11-07/behind-the-scenes-with-film-editor-walter-murch), [UT Austin: Rule of Six](https://wikis.utexas.edu/display/rtf318/Murch%27s+Rule+of+Six), [No Film School](https://nofilmschool.com/2016/11/6-rules-good-cutting-according-oscar-winning-editor-walter-murch)

## 3. Building a sound (craft synthesis from the studied tutorials)
- **Three categories** (Let's Talk Sound Design): representational (seen), additional (implied), stylistic (whoosh, riser, impact).
- **Five classes for short-form** (Clmzy): movement, texture, impact, atmosphere, time. **The core four** (Tim Runia): whoosh, riser, impact, click.
- **SHAPE** (Gavin Herman):
  - **S**ource by energy and intent.
  - **H**one: pitch ±, speed 50/200%, filters. Slice a whoosh at its peak to get an impact; reverse it to get a riser.
  - **A**mplify: low <250 Hz + mid 250 Hz–2 kHz + high >2 kHz layers.
  - **P**lace: peak on the peak-action frame.
  - **E**nvironment: ambience carved out of the 80 Hz–12 kHz voice band.
- **Tension → release** is the grammar: a riser (or a silence) builds, an impact releases, and silence after a hit lets it ring. The quieter the moment before, the bigger the hit feels (the reference reel's vacuum; Clmzy's 1 s dead air).

## 4. Mix and delivery numbers
| Element | Level / setting | Source |
|---|---|---|
| Voice | centre, dry. Chain: HPF 80 Hz, denoise, expander, warmth +3 dB at 110 Hz, light presence, 1.6–2:1 comp, de-ess about 7 kHz, limit −3 dB | Gavin Herman; tuned on the Aura hallway (2:1 lifted the room echo, so 1.6:1 there) |
| UI/accent SFX | −12 to −20 dB under the voice peak | Jason Cooper, Clmzy |
| Ambience | −18 to −24 dB | Clmzy |
| Music bed | −22 to −26 dB under speech (~0.14 gain), ducked 3–4 dB more, EQ-scooped 500 Hz–3 kHz | Jason Cooper, HyperFrames, Gavin Herman |
| Hits over bed | +3 to +6 dB | HyperFrames |
| Master | **−14 LUFS integrated, ≤ −1 dBTP** (platforms turn louder masters down; sources disagree on Reels/TikTok between −14 and −16, so −14 is the safe common target) | [OpenClip](https://openclip.app/learn/audio-normalization), [DEV](https://dev.to/arthurvalle1_a2586dd2b4bc/mastering-for-reels-tiktok-and-youtube-shorts-the-lufs-14-standard-2ck5), [forasoft](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026) |
| Phone check | a bed with its energy under 150 Hz disappears on phone speakers; keep the voice's presence at 2–5 kHz | HyperFrames |

## 5. Sound for a luxury / lifestyle brand (Aura Miami)
- Choose **glassy, clean, airy** textures over cartoonish ones (glass pops, soft whooshes, a dry stamp). Avoid meme SFX such as the vine boom or bruh: they break the luxury register unless it's a deliberate blooper beat.
- **Fewer, better:** one signature sound family per video (e.g. glass pop + airy whoosh), with consistent rotation of takes.
- Money moments get one physical, satisfying "proof" sound (ka-ching, stamp). The payoff (CTA) gets the film's single riser → impact.
