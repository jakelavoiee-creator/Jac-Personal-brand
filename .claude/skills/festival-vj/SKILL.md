---
name: festival-vj
description: Turn one starting image into a pack of seamless, beat-locked festival-stage visual loops (GLSL shaders rendered frame-by-frame to 1080p/4K 60fps MP4) for a VJ to trigger live during a DJ set. Use for "make a VJ loop", "club visuals", "stage visuals from my image", "festival / Tomorrowland-style loop", "buildup / drop visual", "render the next loop in the pack", "make it loop seamlessly at 128 BPM", or any request to design, tweak or export a loop for an LED wall. Free and local: Node + Playwright + FFmpeg, no paid AI video APIs.
---

# festival-vj: beat-locked LED-wall loops from one image

One starting image becomes a family of looks. Each look is one GLSL fragment shader in `looks/`.
`scripts/vj.js` renders it frame by frame in a headless browser and pipes the frames into FFmpeg.
The frame index is the only clock, so a slow laptop renders slower but never drops or blends a frame,
and frame N is mathematically identical to frame 0. Every export is checked for that before encoding.

## Commands (run from the repo root)

```bash
S=.claude/skills/festival-vj/scripts/vj.js
node $S doctor                                                     # check node / ffmpeg / playwright
node $S preview --look 01-deep-groove --image vj/input/stage.jpg   # live loop in the browser; edit the .frag + refresh
node $S still   --look 01-deep-groove --image vj/input/stage.jpg --at 0.25   # one PNG for review (0..1 = loop position)
node $S render  --look 01-deep-groove --image vj/input/stage.jpg             # 16 bars @128 BPM, 4K60 H.264 -> vj/out/
node $S render  --look 11-blg-glitch --text BLG                              # abstract wordmark glitch, no image needed
node $S render  --look 12-blg-genesis --text BLG                             # 120k particles in the abyss become BLG
```

Render options: `--bars 8|16|32` · `--bpm 124..128` · `--fps 60` · `--res 4k|1440p|1080p` (default 4k: the venue wall is 3840×2160)
· `--phrases "B|L|G|BLG"` (phrase atlas for kinetic type; a look can set defaults with a `// phrases:` first line; sample with `phrase(i, phraseUV(i, uv, fill, maxH), lod)`) · `--text BLG` (wordmark, drawn with `assets/fonts/Unbounded.ttf` Black; `--font file.ttf`, `--weight 900`, `--text-width 0.74`) · `--codec h264|hap|prores`
· `--crf 16` · `--maxrate 60M` (default peak-bitrate cap for smooth playback; `off` to disable) · `--frames 120` (quick partial test) · `--format jpeg` (faster frame transfer) · `--gpu swiftshader` (no-GPU fallback)
· `--browser msedge|chrome|chromium` (Windows defaults to Edge for the real GPU) · `--force` (skip the seam gate).

Frame count = round(bars x 4 x 60 / BPM x fps). Default tempo is 124 BPM (melodic house), so 16 bars = 1858 frames. Tell the VJ every loop is 64 beats for Resolume BPM sync.
16 bars at 128 BPM = 1800 frames = 30.000 s exactly.
At 124 BPM it rounds to 1858 frames (effective 123.996 BPM). The loop stays exact and the tempo is off by a hair.

## Workflow (how Claude should run a session)

1. **Anchor.** Confirm the starting image (`vj/input/`) and which slot in `references/look-bible.md` is being made. Read that slot's spec. It is the north star.
2. **Write the look** as `looks/NN-name.frag`. The header comment holds: north star (1 line), zones, motion budget, palette hexes. Prelude uniforms and helpers come from `engine/common.glsl`. Do not redeclare them.
3. **Checkpoint stills** at `--at 0`, `0.25`, `0.5` and `0.75`. Read the PNGs. Critique with Affirm → Delta → Lock: change one thing per round.
4. **Full render** only after the stills are approved. The CLI prints the seam diff, and it must read `0 (perfect loop)`.
5. **Lock.** Record approved looks in the look bible's status table so later rounds never re-randomize them.

## Studying reference clips (motion, not just frames)

Claude sees images, not playing video. To learn how a reference moves, measure it:
```bash
pip install "opencv-python-headless<5" numpy
python3 .claude/skills/festival-vj/scripts/motion.py vj/refs/clip.mp4 --out vj/refs/clip_motion
```
It decodes every frame at native fps and uses dense optical flow between consecutive frames to produce:
`report.md` (tempo/BPM, flash + cut times, per-second speed/zoom/spin/drift/shake, palette per half-second),
`timeline.jpg` (thumbnails + colour + speed/shake/zoom/brightness curves), and `strip_*.jpg`
(10 consecutive frames + flow-direction maps + motion trail and blur composites at the busiest moments).
Read all three, then write a **motion spec** before building: tempo lock, speed in %-of-width per frame, easing,
what moves on kick / bar / phrase, colour cycle. Rebuild the motion in your own original look rather than copying the clip's artwork.

## Energy grammar (client direction)
- Before the build: **pulse** (soft zoom pump on the kick, `kickEnv`).
- Buildup: **earthquake**, a damped rumble on every kick plus constant jitter rising into the drop (128th-note hashed steps, loop-safe).
- Drop: one huge hit + light surge, then a quake on every kick.
- Colour flashes on phrase downbeats, a different colour each time (≤ 3/s).

## Seamless-loop rules (hard requirements)

- Time comes only from `uPhase` (0..1), `uBeat` (0..beats) or the helpers: `cyc(k)` makes **k whole turns per loop**, `kickEnv(sharp)`, `beatPh()`, `barPh()`.
  Use whole-number `k`. With 16 bars: `cyc(1.)` = 1 turn per 16 bars, `cyc(4.)` = 1 per 4-bar phrase, `cyc(16.)` = 1 per bar, `cyc(64.)` = 1 per beat.
- Noise must loop: use `loopFbm(q, per, drift, zPer, oct)` (tiling value noise; whole-number `per`, `drift` and `zPer`), or sample noise on a circle (`cos/sin(cyc(k))`).
- Particles: position = `fract(seed + uPhase * n)` with whole-number `n`, and wrap them off-screen.
- Buildups: `ramp()` (= uPhase) rises 0→1 and snaps back at the seam. That snap is the drop, so put a white flash or a cut at `uPhase≈0`.
- Never `uFrame`-driven motion (grain seeding only). Never `fract(uBeat * x)` for non-integer x.

## LED-wall rules (New City Gas: 3840×2160 16:9 LED wall, dark room)

- **Deep blacks.** Finish every look with `aces()` → `vignette()` → `crushBlacks(col, 0.01–0.02)` → `grain()` (grain is luma-weighted so black stays 0). At least 25% of the frame should sit near black in warm-up looks so the wall reads as depth, not a grey glow.
- **Contrast over detail.** LED pixel pitch eats fine texture. Favour bold shapes, beams and shockwaves over 1-px lines. Min line width ≈ 3 px at 1080p.
- **Flash safety.** Full-frame white strobes ≤ 3 per second (photosensitive-epilepsy guideline). Beat flashes at 128 BPM ≈ 2.1/s are fine. Do not flash on 16th notes.
- Exports are tagged BT.709 limited range with a keyframe every 0.5 s (instant triggering in Resolume / VDMX / MadMapper).
  Offer `--codec hap` (.mov) when the VJ runs Resolume: it plays smoother than H.264 when several layers are stacked.

## Performance notes

- Windows + Intel integrated graphics: the default `msedge` + `--use-angle=d3d11` uses the real GPU. `vj.js` prints the GPU name at start. If it says "SwiftShader", the GPU was not picked up (try `--browser chrome`, or update the Intel driver).
- Heavy look too slow? Render `--res 1080p` (not 4k), use `--format jpeg`, and cap per-pixel loops at roughly 64 texture taps.
- Iterate in `preview` (real-time) and `still --res 1080p` (looks are resolution-independent); only `render` at 4K once approved.
- `--image` is optional. Abstract looks run without one (the plate is black). Text looks read `uText` (screen-aligned mask, mipmapped: `textureLod(uText, uv, 6.)` = glow).

## Files

- `engine/common.glsl`: uniforms + loop-safe helpers + LED finishing. Shared by every look.
- `engine/index.html`: WebGL2 page (deterministic `vj.frame(i)`, `vj.seamDiff()`, live preview HUD with bar/beat counter).
- `looks/*.frag`: one file per look. Copy `01-deep-groove.frag` (image look) or `11-blg-glitch.frag` (abstract + wordmark) as the template.
- `looks/NAME.particles.vert` (optional): GPU particle pass. Line 1 `// count: N`; each vertex is one particle, positioned in closed form from `gl_VertexID` + `uPhase` (no simulation state = seamless). Rendered additively to an HDR buffer; the look samples `uParticles` (mipmapped: `textureLod(uParticles, uv, 3.)` = bloom). Template: `12-blg-genesis.particles.vert` (rejection-samples homes inside `uText`, then spiral-converges).
- `assets/fonts/`: bundled Unbounded (SIL OFL, free for commercial use), so the wordmark renders identically on every machine.
- `references/look-bible.md`: the 10-look pack spec (energy curve, zones, palettes, motion budgets) + status/lock table.
- `scripts/vj.js`: CLI (doctor / preview / still / render).
