---
name: cinematic-editor
description: Cinematic short-form video editor that thinks before it edits, working from ORIGINAL footage of any size (4K, ProRes, HEVC/HDR, VFR, multi-GB files and whole folders) without manual compression. Ingests and indexes footage (proxies, transcripts, shot detection, camera moves, searchable index), plans the story and emotion, then cuts, grades (measured, skin-protected looks), designs sound and captions, renders from the originals, and runs automated QC. Use when the user gives a footage folder or file path, says "ingest my shoot", "find the shot where…", "edit this 4K footage", "make a cinematic reel/short", "grade this", "render in 4K", or asks for any edit that needs story, color, sound and QC together.
---

# Cinematic Editor

**North star:** story first, emotion second, pacing third. An effect earns its place only by serving the first three. Restraint is the default.

## 0. Where the footage lives (read first when files are large)
Chat uploads are capped (the user hit ~30 MB), and a cloud session can't see their disk. **Never ask them to compress footage.** Run the skill where the footage is:
- Claude Code on their machine (desktop app or `claude` CLI), **or**
- a cloud session attached to a Remote Control folder on their machine.

Then point it at the originals:
```bash
python3 scripts/ingest.py all "/Volumes/Drive/Shoot" --project ~/CineProjects/Shoot     # or: bin/cine ingest  (folder picker)
```
First run on a new machine: **Windows** → double-click `Cine Studio.bat` (runs `install.ps1`: winget FFmpeg + Python 3.12 venv + skill into `%USERPROFILE%\.claude\skills`); **macOS** → `Cine Studio.command`; **Linux** → `./install.sh`. Then `ingest.py doctor` verifies codecs/hardware (NVENC, QSV, AMF, VideoToolbox, VAAPI) by real tests.
**Cine Studio** (`scripts/studio.py`, http://localhost:8765): browser upload of any size (resumable 16 MB chunks) → originals into `PROJECT/media` (read-only) → automatic ingest → best moments, search, and edit jobs (built-in pipeline or headless Claude Code).

Full explanation, folder layout, proxy policy, RAW handling and the honest limits: `references/media-ingestion.md`.

## 1. Pipeline (each stage caches; never redo valid work)
| Stage | Tool | Output |
|---|---|---|
| Ingest | `ingest.py all` | inventory, problems + fixes (`media_report.md`), proxies only where they help, audio analysis, word transcripts, recorder↔camera sync |
| Analyze | `footage.py analyze` (part of `all`) | shots (frame-accurate cuts), camera move, subject motion, light, shot size, duplicates, score, contact sheets |
| Describe | **you** look at `cache/sheets/*.jpg` → `footage.py annotate notes.json` | subjects, objects, mood and location in the index |
| Find | `footage.py search "…"` | original file + timecodes (+ the matching transcript line) |
| Brief | `templates/creative-brief.md` (+ creator bible, e.g. `examples/aura-miami-bible.md`) | `plans/brief.md` |
| Plan | `cine.py plan --emotion X` (talking head) or `cine.py montage --music T --emotion X` (music-led) | `plans/edit_plan.json` (every decision has a *why*) + `plans/edl.json`. **Review it before running.** |
| Render → grade → master → QC → report | `cine.py run` | conform from the ORIGINALS (b-roll cutaways, tracking crop, synced audio), per-shot self-checking grade, −14 LUFS master, QC, retention map, report, stage timings |
| Graphics / captions | `viral.py`, `hf_gfx.py`, `transitions.py` on the graded export | HyperFrames overlays, word-synced captions, product popups |
| Inspect | `qc.py`, `retention.py --png`, `style_dna.py compare` | fix → re-render → re-QC until there are no FAILs and every WARN has a reason |
| Learn | `report.py metrics` (real analytics only) → `report.py patterns` | the pattern library (needs ≥ 5 real data points) |

Individual engines:
- `color.py`: analyze, scopes, grade with `--input auto|hdr|apple_log` and `--cuts`, qc with `--ref`
- `music.py`: analyze, cuts with a strategy, fit
- `sfx.py`
- `conform.py`: export presets; it refuses to upscale silently

**Resolution vocabulary** (never mix these up):
- original: the camera file
- analysis: 256 px, used for measurement
- proxy: 1080p H.264, for viewing
- timeline: the edit frame
- export: the delivered file

**Proxy time = original time**, so an edit decided on proxies renders from the originals with the same numbers.

## 2. Think before editing
1. **Brief** (write it down): who it's for, the one feeling, the one takeaway, platform and length, and the brand rules (the creator bible, if one exists).
2. **Inventory:** read `media_report.md`. Note what can't be used, plus the mix of frame rates, HDR and log. Choose the timeline fps and the export (native resolution first).
3. **Find the story in the footage:**
   - search the transcripts for the hook, the payoff and the proof
   - search the shots for the opening image, b-roll for each key line, and the closing image
4. **Plan the emotion curve and retention beats** before any effect: hook ≤ 3 s, a change every 2–4 s in fast styles, holds where a line must land.
5. **The decision rule for every effect, sound, caption, grade move and transition.** Ask:
   - Does it serve the story?
   - Does it serve the emotion?
   - Does it help retention without breaking the mood?
   - Is it motivated by something in the picture or sound?
   - Is it the simplest way to get the result?
   - Does it fit the brand and this platform?
   - Will it still feel right on the third watch?
   - Does it compete with something more important?
   - Can a phone viewer read or hear it?
   - Would a top editor keep it?

   **If the answer is unclear, don't add it.**

## 3. Rules that are easy to break
- **Originals are read-only.** All writes go inside the project workspace (enforced in code).
- **Never silently lower quality.** `conform.py` stops when a choice would upscale (for example a 4K vertical cropped from 4K landscape gives only 1215 px wide). Offer native 1080×1920, or get explicit OK for `--allow-upscale`.
- HDR: export true HLG (`hdr_hlg_*`), or tone-map to SDR deliberately. Never ship washed-out HDR.
- **VFR** is conformed to the capture grid by timestamp (verified frame-exact). Don't "fix" it another way.
- **Separate audio:** use the measured sync (`"in": "SYNC"` in the EDL). Confidence below 3 means it isn't a sync source.
- **Describe before you claim.** Search says when shots aren't described yet; never invent what footage contains.
- **Never invent performance data** in reports. Separate measured facts from judgement.
- **Time:** run `ingest.py estimate`. If a full-quality result won't fit in 15 min, say so and propose the trade-off: 1080p first and 4K after approval, fewer graphics windows, or hardware encode.

## 4. Files
- `scripts/`:
  - media: `ingest.py`, `footage.py`, `conform.py`, `medialib.py`
  - brain: `cine.py`, `retention.py`, `style_dna.py`, `report.py`, `signals.py`
  - engines: `color.py`, `music.py`, `qc.py`, `sfx.py`, `transitions.py`, `viral.py`, `reel.py`, `hf_gfx.py`
- `presets/`:
  - `emotions.json` (25 emotions)
  - `color-presets.json` (23 looks with every field)
  - `delivery.json` (platform specs, verification status marked)
- `references/`:
  - `editing-intelligence.md`: the 24 systems, each with its status (built / guided / partial) and its procedures
  - `emotion-engine.md`, `captions.md` (10 styles), `transitions-motion.md`, `color-grading.md`, `sound/` (8 categories)
  - `media-ingestion.md`, `research-library.md` (sources + an honest access log)
- `templates/`: creative brief, creator bible
- `examples/`: the Aura Miami bible, 8 scenario tests + open weaknesses, media test report
- `bin/cine`, `install.sh`, `requirements.txt`
