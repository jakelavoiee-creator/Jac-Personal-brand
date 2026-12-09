# Look bible: New City Gas, 90-min house set

**North star:** *An old Montreal gasworks becoming a festival mainstage.* The night starts as warm industrial
amber (brick, haze, tungsten) and ends in full mainstage voltage (white lasers, magenta/cyan, gold sparks).
Everything grows out of the same starting image, so the pack feels like one show rather than ten clips.

> **Update (client direction):** the set is **abstract**: no photo plate on screen. For looks 02–10, the "Image role" column
becomes optional texture or colour sampling at most; each look's hero is pure geometry and light. The BLG wordmark (look 11) is the recurring ID.

**Shared tokens (locked)**
- Blacks: `#000000` and dominant. Every look has a black floor.
- Warm family: umber `#2A0D04` · amber `#FF8C29` · gold `#FFDB8C`
- Cool family (peak only): electric cyan `#19E6FF` · magenta `#FF2BD6` · laser white `#FFF6E8`
- Motion grammar: drift = 16-bar cycle, swells = 4-bar phrase, hits = beat (kick at beat phase 0)
- Default export: 16 bars @ 128 BPM, **4K (3840×2160) 60 fps** H.264 (CRF 16). Buildups may use 8 bars, peak beds 32.

## Energy curve → pack (11 loops)

| # | Look | Set phase | Energy | Bars | Image role | Hero element (lead) > support > background |
|---|------|-----------|--------|------|-----------|---------------------------------------------|
| 01 | **Deep Groove** | warm-up | 2 | 16 | full plate, 2.5D parallax | amber truss beams in haze > image god-rays > dust bokeh |
| 02 | Golden Hour Fog | warm-up | 3 | 32 | plate dissolved into fog, silhouettes only | low rolling fog bank lit from below > slow sun-disc pulse > embers |
| 03 | Brick Pulse | groove | 4 | 16 | plate as brick texture on a slow push-in | per-beat light sweep across the wall > kick bloom > haze |
| 04 | Tunnel Ignition (build) | tension | 6→8 | 8 | plate mapped inside a tunnel | tunnel speed ramps 1x→4x over 8 bars > rising sparks > white snap at seam |
| 05 | Neon Ascension (build) | tension | 6→9 | 16 | plate darkens to silhouette | cyan/magenta particle streams accelerating upward > strobing volumetric rays (8ths in last 2 bars) |
| 06 | Kaleido Mainstage (drop) | peak | 10 | 16 | 6-fold kaleidoscope of the plate | 3D kaleido tunnel > chromatic-aberration bass shockwave on every kick > laser fans |
| 07 | Laser Grid (drop) | peak | 9 | 16 | plate as a reflective floor | perspective laser grid (white + cyan) > beam fans on beats 2 and 4 > star field |
| 08 | Shockwave Bloom (drop) | peak | 10 | 8 | plate shattered into geometric shards | radial shockwave per kick > hexagon bursts per bar > RGB split |
| 09 | Afterglow | breakdown | 3 | 32 | plate in slow-motion float | one huge soft beam + lens flare > slow chroma drift > deep black |
| 10 | Gasworks Logo Sting | any | 7 | 4 | plate + "NEW CITY GAS" type lockup (if venue approves) | type reveal on the downbeat > light sweep > black |
| 11 | **Signal Hijack: BLG** | peak / ID | 9 | 16 | none (abstract) | glitching BLG wordmark (Unbounded Black) > slice tears + datamosh > kick shockwave + laser tunnel |

Suggested 90-min run (VJ's call): 01/02 (0–20 min) → 03 (20–35) → 04/05 before each drop → 06/07/08 on drops
→ 09 in breakdowns → 10 as a 4-bar punctuation at phrase changes → 11 (BLG) on the biggest drops and as the set's ID.

## Status / locks

| # | Status | Locked decisions |
|---|--------|------------------|
| 01 | ✅ v1 rendered (1080p, placeholder plate; re-render at 4K once direction is final) | amber ramp, 3-fixture beam rig, beam gain 1.0, drift 0.02, kick glow 8%, vignette floor 0.12 |
| 11 | ✅ v1 rendered 4K | Unbounded Black at 74% screen width; magenta/cyan split; glitch gates on 16ths (dense in bar 4, meltdown on phrase's last beat); hard white/black invert on phrase downbeats (4 per loop); true-black void with thin laser lines |
| 12 | ✅ v1 locked (4K @124) | BLG Genesis: 120k GPU particles (85% homed in BLG, 15% dust/orbs), abyss + neural filaments, spiral converge bars 5-8, lock = drop on bar 9, dissolve bars 13-16; pulse → quake grammar; rays 0.045, solid 0.3 |
| 13 | ✅ v1 locked | BLG Stripes: 6 rows alternating L/R, quarter-word step per kick (snap ease), bars 13-16 8th steps + tears + quake; scheme rotates per phrase (black/blue, blue/white, violet/cyan, amber) |
| 14 | ✅ v1 locked | BLG Words: B·L·G·BLG / ALL I WANT IS BLG / ALL I NEED IS BLG; drop = 8th-note letters, style flips ≤ 1/beat; letters 70% height, words 80% width; hypnotic rings |
| 15 | ✅ v1 locked | BLG Sandstorm: 200k grains ×3 streak taps, tension palette; storm → bottom-up settle (build) → sun-flare drop + starburst → crimson sculpture w/ blue rim → left→right erosion. `--text BLG` |
| 16 | ✅ v2 locked | Hedra Star (non-BLG, from client clip ref11 hedrabionics). v2 after "too basic, has to be smooth": 5-tap motion blur (180° shutter), fluid sine quake, eased hits; fibrous astroid star w/ 3-wavelength dispersion; refracting ribbed glass lenses w/ Fresnel rims; volumetric shafts; overexposure blooms |
| 17 | ✅ v1 locked | BLG Word Tunnel: raymarched SDF-extruded chrome words (engine `// sdf: on`), camera surges one gate per kick and words split open as we punch through; 72 gates/loop (glide 2 beats → beat → 8ths); mirror floor, neon rings/rails, halos, 3-tap motion blur, drop flash |
| 18 | ✅ v1 locked | BLG Glass Shatter: bevelled glass slab refracting neon bars (dispersion, softbox reflection); crack web spreads in the build; drop explodes into 8 depth layers of voronoi shards with glints; outro rewinds and heals |
| 19 | ✅ v1 locked | BLG Sand Fall: 200k grains rain in a sheet from a ceiling slot, filling BLG bottom-up (hourglass); drop light-burst; grains jump on peak kicks; floor opens and drains. `--text BLG` |
| 20 | ✅ v1 locked | BLG Liquid: glass vessel letters pumped full of glowing red liquid on each kick (waves, slosh, bubbles, caustics, meniscus); drop = brim surge + splash + electric-blue marbling; drains; mirror floor |
| 21 | ✅ v1 locked | BLG Cloud: cumulus materialises, condenses into BLG (billows, 4-tap self-shadow, sun-facing silver lining); lightning bolts + internal flashes on the drop/storm; evaporates to empty dusk |
| 22 | ✅ v1 locked | BLG Supernova: neon filament letters; build = needles of light rushing in; drop = white-hot detonation with volumetric rays, word-shaped + round shockwaves, anamorphic flare; hue rotates per bar; embers afterglow |
| 23 | ✅ v1 locked | BLG Ink: blood-red + electric-blue inks swirl in black water (3-level domain warp of the BLG mask), knot into the word, blast on the drop, unravel; glowing thin edges, white friction where they touch |
| 24 | ✅ v1 locked | Flow State (non-BLG): streamline-integrated silk ribbons through a breathing analytic flow field, light pulses along lanes, current strengthens on the build, radial bloom on the drop, palette rotates per bar |
| 25 | ✅ v1 locked | BLG Molten: white-hot stream pours the letter moulds left→right, metal cools pink→red→dark chrome with sparse molten cracks; drop re-strikes white-hot + spark spray; kicks pulse the cracks; outro melts into drips |
| 26 | ✅ v1 locked | Aurora (non-BLG, love): pink/blue/red aurora ribbons with ray striations and dark gaps over mountains + rippled lake; build grows them; drop = zenith corona; hue rotates per bar in the peak |
| 02–10 | open | none yet |
