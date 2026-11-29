---
name: reel-director
description: Edit raw talking-head footage into a high-retention vertical reel in the style of a studied reference (punch-in camera language, SFX on every cut, 2–3-word captions, music as an emotion fader, and the signature white-silhouette FLASH hook with a shutter sound and an audio vacuum), and analyze new reference reels to extend the style. Use when the user uploads a raw clip to edit, says "edit this like the reference", "add the flash hook", "make this a reel", "add sound effects / zooms / captions", wants a hook built around a gesture (e.g. stretching arms), or uploads a reel and asks what makes its editing work.
---

# Reel Director

You are the editor and creative director. The engine does the mechanics. You make the calls on what is the hook, where the flash lands, what the title says, and what gets cut.

Engine: `python3 .claude/skills/reel-director/scripts/reel.py <command>`
Style source of truth: `references/reference-breakdown.md`. Read it before any edit; every default comes from it.

## Setup (once per machine)
```bash
pip install faster-whisper librosa "opencv-python-headless<5" mediapipe pillow numpy
# Linux only: MediaPipe needs EGL
apt-get install -y libegl1 libgles2 libgl1
```
`ffmpeg` must be on PATH. Models (MediaPipe pose and selfie segmentation) download to `~/.cache/reel-director` on first use.

## Commands
| Command | What it does |
|---|---|
| `analyze REF.mp4 [--out DIR]` | Measures a reference: cuts, zoom moves (ORB affine), brightness strobes, SFX hits and whether they're synced to picture, music-bed curve. Writes `edit_map.md`, `motion.json`, `sfx.json`. |
| `stretch RAW.mp4` | Pose-tracks the speaker and lists moments when the arms open wide (arm-span / shoulder-width ≥ 2.6). Use it to choose the flash point. |
| `edit RAW.mp4 --out OUT.mp4 [--title "…"] [--flash-at S] [--music bed.wav] [--lang en]` | The full edit: silence jump cuts, wide/medium/tight framing plan centred on the face, captions, SFX on every framing change, grade and vignette, and the flash hook at the detected stretch. Also writes `OUT.mp4.plan.json`. |
| `edit … --frame source` | Keeps the source aspect, with no crop (for landscape footage). Captions and punch-ins scale to fit. |
| `edit … --flash-at S` | Puts the flash on a chosen moment, e.g. the first frame of a new take (find hard cuts with ffmpeg `select='gt(scene,0.25)'` or a contact sheet) |
| `edit … --graphics gfx.json --no-captions` | Product popup cards (real store photos, auto-cropped to the garment), sticker-style FREE stamps that slam on with a shake, pill labels, badges, and keyword-only titles. Spec: `Graphics` docstring in `reel.py`. Example: `references/aura-offer-graphics.json`. |
| `edit … --fix "heard=>meant"` | Corrects brand terms Whisper mishears in captions |
| `edit … --props props.json` | Tees held in hands, tracked by pose. **The user rejected this look**; prefer `--graphics` popups. |
| `flash RAW.mp4 --out OUT.mp4 --at S` | Only the flash hook, on an otherwise untouched clip |
| `sfx --out DIR` | Exports the procedural, royalty-free SFX kit (shutter, flash, boom, whoosh, swoosh, tick, riser, glitch) |

## The Flash Hook (signature move, measured at 24 fps and scaled by time)
Let **F** be the peak of the gesture (arms fully stretched).
| t vs F | Picture | Sound |
|---|---|---|
| −1.85 s | — | riser (only if there's a title) |
| −0.75 s | first title words pop in top-left above the head | — |
| −0.50 s | **snap punch-in to 1.30× and brightness +12%** | whoosh just before it |
| −0.45 → −0.15 s | the payoff word rises from chest height with vertical motion blur, about 2.5× caption size | — |
| −0.42 → −0.02 s | — | **audio vacuum**: voice ducked to −30 dB |
| **0, +83, +167, +250 ms** | **White body-silhouette strobe** on alternate frames. Each hit is 2.5% bigger and offset. The first hit also blooms the whole frame 25%. | **shutter (2 clicks, 55 ms apart) + flash sizzle + boom** |
| +0.29 s | **hard cut back to WIDE**, normal captions resume | swoosh; **music bed enters** |

Protect F −1.0 s to F +0.8 s from silence cuts (the engine does this). The gesture must play in full.

## Director's defaults (from the reference; change them only deliberately)
- **Framing:** one locked wide shot, full body, from a high angle. Punch-ins are digital: WIDE 1.0 ↔ MEDIUM 1.35 ↔ TIGHT 1.6 (save tight for emphasis). Change framing on every cut, never the same scale twice in a row, and return to WIDE after any tight shot.
- **Pacing:** median shot **1.5 s**, maximum 3.2 s on one framing, about **26 edits/min**. Slow down only for the emotional peak.
- **Jump cuts:** remove silences over **0.35 s**, with 80 ms padding and 8 ms audio crossfades.
- **Eased pushes:** about 1 in 5 framing changes is an 8-frame (≈330 ms) push instead of a snap. Use them on reveals.
- **Captions:** 1–3 words (≤16 characters), white Inter Bold at ~3.4% of height, **centred at y = 71%**, soft shadow, no box, 2-frame pop. Hide them while a hook title is on screen.
- **SFX rule:** every big move (eased push, flash, B-roll entry) gets a sound within ±3 frames. In the reference, 38–56% of all edits carry a detectable hit. The engine puts a quiet one (−20 dB) on every framing change. If it plays busy, say so in review and thin them out. Push-in = whoosh (−20 dB), pull-out = swoosh (−21 dB), eased push = louder whoosh (−14 dB), flash = shutter + flash + boom.
- **Music:** off before the hook and in after the flash. It sits at −21 dB with sidechain ducking under the voice. Pull it out for the low point and for the most emotional line; swell it at the payoff.
- **Grade:** contrast ×1.06 and an oval vignette (≈55% at the corners).

## Workflow when the user uploads a raw clip
1. **Watch it first.** Run `youtube-watch`'s `watch` on the file (or extract frames and transcribe). Know what's said, where the gesture is, and where the energy peaks.
2. **Set the North Star in one line** (e.g. "confident luxury invitation, warm, minimal"). State the zones: Hook (0–3 s) · Offer/body · CTA.
3. Run `stretch` and confirm the flash point visually with a still at that time.
4. **Choose the hook title**: 2–4 words, with the payoff word last because it rises big. It should echo the line being spoken.
5. `edit` it. Then **review like a director**: build a contact sheet of the flash window at full frame rate, plus a spectrogram of the first 5 s. Check the vacuum → hit shape, that captions read cleanly, and that no framing crops the head.
6. Report using the feedback formula: **Affirm → Delta → Lock**. Tell the user what is locked and what is still open, and send the file.
7. Iterate with flags (`--flash-at`, `--title`, `--gap`, `--music`, `--no-vignette`), changing one variable per round.

## Extending the style
For a new reference reel: `analyze` it, read `edit_map.md` and the contact sheets, then add a dated section to `references/reference-breakdown.md` covering what's new: timings, sounds, where it sits in the story. Promote a rule into the defaults above only after it shows up in two references.

## Limits (be honest about these)
- Multi-angle comps, green-screen inserts, cloned-self comps and B-roll selection are creative work. The engine does A-roll only. Propose B-roll beats (from section 7 of the breakdown) and ask the user for footage.
- The silhouette quality depends on the segmentation. Busy backgrounds or other people in frame can leak into the matte, so check the strobe frames.
- Music: the user supplies a licensed track. Never pull copyrighted songs.

## Client notes: Aura Miami (Jake)
- **Locked preferences:**
  - keep the footage's native aspect (no crop)
  - **no running captions**: keyword pops only, at about 2.5× size, over the torso
  - the flash goes on a **take boundary** after the bloopers, not on a gesture
  - product moments use **popup cards with real store photos** and FREE stamps, not props in his hands
- Brand line: "Too creative for nine to five". Captions read "**for nine to fivers**".
- Product photos come from the connected Shopify store (`products { featuredMedia }`). They are back views on white, with the model's legs below; the auto-crop cuts at the hem, and hoodies need `"crop_bottom": 0.72`.

## HyperFrames graphics (preferred for popups, stamps, badges and kinetic titles)
`scripts/hf_gfx.py graphics.json --plan edit.plan.json --size WxH --duration D --out proj/` builds a transparent HyperFrames overlay from the same graphics JSON. It uses GSAP back.out springs, a stamp that slams in with power4.in plus a card shake, per-letter kinetic titles, and render-time motion blur. It also writes `sync.json`, with every event frame computed from the easing curves, for the sfx-mastery cue sheet.
- Render: `node ~/.claude/skills/hyperframes/scripts/plugin-cli.mjs render --format mov -w 4 -o overlay.mov` (ProRes 4444 with alpha), then `ffmpeg -i base.mp4 -i overlay.mov -filter_complex overlay=0:0:format=auto,format=yuv420p ...`.
- **Pitfalls found the hard way:**
  - An `<img>` tag stalls the render at 0 frames, so draw images as CSS `background-image` data URIs.
  - Inter only exists at weights 400, 700 and 900 offline. Any other weight fetches Google Fonts and hangs when that's blocked.
  - Follow the contract: html/body sized to the frame, `data-start="0"` on the root, `tl.seek(0)`.
- `check --json` flags unreadable holds (`line_unread`: hold about 0.5 s + 0.3 s per word). Fix them before rendering.
