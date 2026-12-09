# Handoff: BLG show visuals (New City Gas, Montreal)

You are continuing work started in a cloud session. Read this first, then `.claude/skills/festival-vj/SKILL.md`,
`.claude/skills/festival-vj/references/look-bible.md` and `vj/refs/REFERENCES.md`.

## The project
- 90-min melodic/organic house set (refs: Kiesza "Hideaway", Marten Lou, Luch). DJ: **BLG**.
- Deliverable: a pack of seamless, beat-locked **3840×2160 60 fps** MP4 loops that the club VJ triggers and layers live in Resolume.
- Default tempo **124 BPM**, 16 bars = 64 beats per loop (VJ sets Resolume BPM sync to 64 beats).
- Free, local tools only: GLSL shaders → Playwright (Edge on Windows) → FFmpeg, via `.claude/skills/festival-vj/scripts/vj.js`.
- This machine: ASUS ExpertBook, Intel integrated graphics. That's why we moved here: the cloud had no graphics chip (0.6 fps at 4K).

## Client direction (locked)
- **Abstract** visuals; no photo plate. Wordmark "BLG" in a wide bold font (bundled Unbounded Black).
- Energy grammar: **pulse** on kicks before the build → **earthquake shake** through buildups → huge hit on the drop, then a quake on every kick.
- Hypnotic, shifting colour plus **colour flashes** (≤ 3 per second for photosensitivity safety).
- BLG should *form out of abstract matter*: particles in space (done), sand storm, ink, light bars, glitch…
- Not just BLG: the show needs non-BLG layers for **dance, love, sexual tension, crazy motion graphics**, built as multi-layer stacks.
- Reference GIFs (10, batch 1) are analysed in `vj/refs/REFERENCES.md`. They are third-party film clips: use them for **motion and mood only, never on screen**.
  The client is sending many more refs → build a **full 90-minute storyboard** from them.
- Real dancers/silhouettes: shaders can't make realistic people; client may supply own or free-licence (Pexels/Pixabay) footage → a footage layer through our effects is planned (not built yet).

## Built and locked
| Look | File | Status |
|------|------|--------|
| 01 Deep Groove | `looks/01-deep-groove.frag` | image-based (placeholder plate); likely superseded by abstract direction |
| 11 Signal Hijack (BLG glitch) | `looks/11-blg-glitch.frag` | rendered 4K @128 (magenta/cyan peak ID) |
| 13 BLG Stripes | `looks/13-blg-stripes.frag` | locked; render 4K here (`render --look 13-blg-stripes`) |
| 14 BLG Words | `looks/14-blg-words.frag` | locked; render 4K here (`render --look 14-blg-words`) |
| 15 BLG Sandstorm | `looks/15-blg-sandstorm.frag` + `.particles.vert` | locked; render 4K here (`render --look 15-blg-sandstorm --text BLG`): heavy (600k points) |
| 16 Hedra Star | `looks/16-hedra-star.frag` | locked; render 4K here (`render --look 16-hedra-star`) |
| 17 BLG Word Tunnel | `looks/17-blg-tunnel.frag` | locked v1; render 4K here (`render --look 17-blg-tunnel`): raymarched, heaviest look; `#define TAPS 1` for a fast test |
| 18 BLG Glass Shatter | `looks/18-blg-glass.frag` | locked v1; `render --look 18-blg-glass` |
| 19 BLG Sand Fall | `looks/19-blg-sandfall.frag` + `.particles.vert` | locked v1; `render --look 19-blg-sandfall --text BLG` |
| 20 BLG Liquid | `looks/20-blg-liquid.frag` | locked v1; `render --look 20-blg-liquid` |
| 21 BLG Cloud | `looks/21-blg-cloud.frag` | locked v1; `render --look 21-blg-cloud` |
| 22 BLG Supernova | `looks/22-blg-supernova.frag` | locked v1; `render --look 22-blg-supernova` |
| 23 BLG Ink | `looks/23-blg-ink.frag` | locked v1; `render --look 23-blg-ink` |
| 24 Flow State | `looks/24-flow-state.frag` | locked v1 (non-BLG); `render --look 24-flow-state` |
| 25 BLG Molten | `looks/25-blg-molten.frag` | locked v1; `render --look 25-blg-molten` |
| 26 Aurora | `looks/26-aurora.frag` | locked v1 (non-BLG); `render --look 26-aurora` |

Fast preview flags (new): `--res 360p --fps 30 --define TAPS=1 --start 4bar --frames 8bar` = 15 s build→drop→peak highlight without motion blur.
| 12 BLG Genesis | `looks/12-blg-genesis.frag` + `.particles.vert` | locked; 4K render @124 was running in the cloud. **Re-render it here** |

Engine features: seam check (frame N = frame 0), `--text` wordmark texture, GPU particle pass (`NAME.particles.vert`, 120k points),
`scripts/motion.py` (optical-flow analysis of reference clips: speed, zoom, spin, shake, flashes, tempo, strips).

## Playback (client answer: NOT using Resolume)
- Deliver **H.264 MP4** (universal). Renders cap peak bitrate at 60 Mbps by default (`--maxrate`), since Genesis hit ~90 Mbps uncapped.
- No Resolume means no automatic BPM sync. Ask the client what software or person plays the loops at the venue
  (club's own system? their laptop?). If tempo-locking matters, render loops at the DJ's actual set BPM (`--bpm`).

## Next steps
1. Speed test: `node .claude/skills/festival-vj/scripts/vj.js render --look 12-blg-genesis --text BLG --frames 120 --out vj/out/speedtest.mp4`.
   Confirm the `gpu` line names Intel (not SwiftShader); note the fps.
2. Full render: `node .claude/skills/festival-vj/scripts/vj.js render --look 12-blg-genesis --text BLG` (defaults: 4K, 124 BPM, 16 bars).
3. Analyse new refs from the client with `motion.py` (put them in `vj/refs/`), extend `REFERENCES.md`.
4. Write the 90-min storyboard (sections × looks × layers × BLG moments), then build: background worlds (abyss, ink, light bars),
   mid layers (particles, time-echo trails, rays), top layers (BLG reveals: sand storm, ink, light bars), flashes/glitch.
5. Work loop per look: checkpoint stills at 1080p (`still --res 1080p --at …`) → critique (affirm / one change / lock) → 4K render.
6. Commit code to branch `claude/eloquent-mendel-70nw56` (MP4s stay out of git: `vj/out/` is ignored).
