# Caption design: what the degree taught

Sources:
- the user's Short `g5-_iPawguk` (caption design steps)
- the Hormozi-style caption tutorial `O6-1Bd6SaXg` (859K views)
- HeyGen HyperFrames `captions.md`
- the short-form guides `R9Uu0JtvyMg` and `dn9WHInXzGM`
- the measured reference reel ("J'arrête le hockey")

Gemini watched most of the videos with its lite model, so treat their exact numbers as close estimates.

## Why captions matter
Most feeds autoplay muted. Captions are the hook's second channel, and "always include auto-captions" is a rule in every guide. The first 5–10 s deserve animated text rather than plain subtitles (dn9WHInXzGM).

## Three styles the engine ships (`captions.style`)
| | **hormozi** (energy, education, offers) | **luxe** (fashion, premium, Aura Miami) | **clean** (documentary, story) |
|---|---|---|---|
| Font | Tanker (≈ "The Bold Font"), ALL CAPS | Satoshi Light + Boska Italic for emphasis | Satoshi Medium |
| Size | 5.6% of height, money ×1.22, emphasis ×1.15 | 4.4%, emphasis ×1.45 | 3.6% |
| Colour | white; **green #22E37A** for numbers and money; **yellow #FFE14A** for emphasis | white 95%; emphasis ice blue #CFE6FF | white; emphasis yellow |
| Contrast | black glow (0.9u + 1.8u) + 1-px hard drop | soft shadow | soft shadow |
| Words per group | 1–3, ≤ 16 chars | ≤ 4, ≤ 26 chars | ≤ 3, ≤ 19 chars |
| In | scale 0.6 → 1 in 0.2 s, `back.out(2.6)` (pop) | per word blur 6 px → 0, 0.13 s, 67 ms stagger | 0.1 s fade + 8 px rise |
| Out | 0.08 s fade then a hard kill (`visibility: hidden`) | same | same |
| Tilt | ±4° on every 4th card (breaks fatigue; source: −12°…+8°) | none | none |
| SFX | ka-ching on money cards, pop on emphasis cards | none by default (luxury restraint) | none |

## Rules (with sources)
1. **Group by breath:** break at punctuation, at a ≥ 150 ms pause, or at the word/character limit (HyperFrames). Energy content uses 2–3 words, conversational 3–5, calm 4–6.
2. **One group on screen at a time.** Hold until the next group if the gap is < 0.35 s (no flicker), and hard-kill every group at its end (HyperFrames).
3. **Isolate power words** on their own card, bigger and in the accent colour: numbers, money, the brand, the promise (Hormozi breakdown).
4. **Colour means something:** green = money and numbers, yellow = emphasis. Never more than one accent word per card unless it's a number pair.
5. **Placement:**
   - Portrait: the caption's bottom edge at ≥ 672 px from the bottom (y ≤ 1248 of 1920), above the platform UI. Hormozi places the baseline 32–42% up from the bottom.
   - Landscape: 80–120 px from the bottom, or y ≈ 80%.
   - Never over the face. Stay inside the 80% title-safe box.
6. **Readability:** about 19 characters per line max (R9Uu0JtvyMg). A line needs about 0.5 s + 0.3 s per word to be read (HyperFrames holds), so very fast speakers get shorter groups, not shorter holds.
7. **Contrast by background brightness:**
   - under 60 → white text with a glow is enough
   - 60–180 → add a stroke or shadow
   - over 180 → a sized scrim at 30–40%, never a full-width bar (HyperFrames)
8. **Don't double up:** when a big reveal, counter or measure is on screen, the caption steps aside. The engine skips those groups automatically.
9. **Motion budget:** entrances ≤ 0.3 s (the user's Short). Captions never float, breathe or jiggle continuously in a luxury register. The Hormozi "jiggle" loop is an energy-niche choice only.
10. **Typography craft:** bold weights, slightly tightened tracking, a soft shadow or glow so text never melts into highlights (the user's Short). Sans for body, a display face only for emphasis.

## Picking a style
- An offer or education beat for a broad audience → **hormozi**.
- Brand, fashion, lifestyle, Aura Miami → **luxe** (or no captions plus keyword reveals, which this client chose for the offer reel).
- Storytelling or emotional documentary → **clean**.
