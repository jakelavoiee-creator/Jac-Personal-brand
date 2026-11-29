---
name: transitions
description: Seamless editor transitions (whip pan, zoom-through, zoom-out, spin, glitch, flash/white dip, light leak, impact shake) rendered frame-accurately around a cut, each with its paired sound recipe and lead time. Use when an edit needs transitions between takes, scenes, b-roll or sections, when the user asks for "smooth/seamless transitions", "whip", "zoom transition", "glitch", "light leak", or when choosing which transition fits a moment.
---

# Transitions

Engine: `python3 .claude/skills/transitions/scripts/transitions.py` (`list`, `demo A.mp4 B.mp4 --type whip_left --out x.mp4`)
Import it in other renderers: `transitions.apply(name, frame, t, t_cut)` returns the processed frame. It is a no-op outside the window.

Every transition is an effect applied to whichever clip is on screen, mirrored around the cut (`u` −1 → 0 on A, 0 → 1 on B). The motion blur at the cut hides the edit, so the two clips never need cross-blending.

| Type | Duration | Build | Sound (from `SPECS`) | Use it for |
|---|---|---|---|---|
| `whip_left/right/up/down` | 0.30 s | A accelerates out (ease-in), B decelerates in (ease-out) from the opposite side; peak shift 35% of width, directional blur 22% of width at the cut | short whoosh, peak on the cut (−0.10 s start offset in SPECS) | energetic topic change, location change, list beats |
| `zoom_in` | 0.40 s | A scales 1→1.8× with radial blur, B lands 1.6→1.0× | zoom whoosh peaking on the cut + quiet low impact | "here's the thing", reveals, start of the offer |
| `zoom_out` | 0.40 s | A pulls to 0.7×, B settles from 1.35× | zoom whoosh, −9 dB | release, stepping back, recap |
| `spin` | 0.40 s | ±45° rotation with a 1.25× safety zoom and radial blur | medium whoosh | playful beats, product spins; **use sparingly** |
| `glitch` | 0.25 s | RGB split 3% of width, slice tears, a 2-level posterise on the cut frames | glitch hit, −0.04 s | tech/digital, "error", bloopers, before/after |
| `flash` | 0.25 s | 2 frames up to white (ease (1+u)^6), 4 frames down | camera flash + low impact | photo or product reveal, punctuation; the hook's strobe is its big brother |
| `light_leak` | 0.60 s | warm (255,170,90) gaussian band sweeping left→right, screen-blended, peaking at the cut | soft medium whoosh, −14 dB | lifestyle, warm and emotional, luxury mood |
| `shake` | 0.30 s | decaying random translate/rotate, 2.5% amplitude, 1.04× safety zoom | low impact | on hits and stamps, not scene changes |

## Choosing (director's rules)
1. **A transition must mean something.** It marks a change of place, time, topic or energy. Inside one continuous thought, use a plain jump cut or a punch-in.
2. **Match the motion:** if the camera or subject moves left at the end of A, whip left. A zoom-through suits a forward move or a "lean in" line.
3. **One family per video:** pick 1–2 types and repeat them so they become the video's language. Mixing whip, spin, glitch and leak in 30 s reads as a template.
4. **Duration:** 0.25–0.4 s for short-form, never longer than 0.6 s. Short-form viewers punish slow transitions.
5. **Always pair with sound**, peak-aligned on the cut (see `sound-for-animation`). A silent whip feels broken.
6. **Takes and bloopers:** blooper → real take is a good moment for `glitch` or a record scratch on a hard cut; take → b-roll suits `whip` or `zoom_in`.
7. Leave **≥ 2 s** between transitions on a talking head.

## Verify
Render `demo` on the two real clips, build a 12-frame contact sheet across the window, and check:
- the blur peak sits on the cut frame
- there are no black or reflected borders (raise the safety zoom if so)
- the sound peak lines up on the cut
