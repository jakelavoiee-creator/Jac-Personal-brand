# Media ingestion: working from original 4K footage

## The honest part: where the 30 MB limit comes from
The ~30 MB ceiling comes from **chat attachments**: a file uploaded into a Claude conversation goes through the app's upload limit. Uploads also land in a cloud container that holds a copy of the file and nothing else. The skill can't change that limit. What removes it is **where the skill runs**:

| Where Claude runs | Can it read your original 4K files? | Size limit |
|---|---|---|
| Chat upload (claude.ai / app attachment) | Only the uploaded copy | The app's upload cap (the ~30 MB you hit) |
| Cloud Claude Code session (like this one) | No: it can't see your disk | Only files in its repo or container |
| **Claude Code on your computer** (Claude desktop app → Code, or `claude` in Terminal) | **Yes, in place**, from any drive you give it access to | Your disk and RAM (multi-GB files are fine) |
| Cloud session + **Remote Control** folder from your computer | Yes. Commands run on your computer, in the folder you share | Your disk |

**So the workflow is to run this skill where the footage lives.** Open Claude Code on your Mac in a project folder (the skill ships in this repo under `.claude/skills/`, so a clone of the repo brings it along), then say *"ingest /Volumes/T7/Shoot_0412"*. The scripts read the originals directly with FFmpeg. Nothing is uploaded, compressed or split. Claude only ever sees:
- numbers (metadata, measurements)
- small JPEG contact sheets and stills (≈50–150 KB each)
- transcripts

For a "large file", that's the same amount of context as for a small one.

## One-time setup (on the machine with the footage)
**Windows:** double-click `Cine Studio.bat` in this folder. The first run executes `install.ps1` (FFmpeg and Python 3.12 via winget, a venv in `%USERPROFILE%\.cine`, the skill copied into `%USERPROFILE%\.claude\skills`, hardware check), then opens Cine Studio at http://localhost:8765. Uploads go to `%USERPROFILE%\CineProjects\Studio\media`.

**macOS / Linux:**
```bash
cd Jac-Personal-brand/.claude/skills/cinematic-editor && ./install.sh
```
`install.sh` does three things:
- installs FFmpeg (Homebrew on macOS) and the Python libraries
- links the `cine` command
- runs `ingest.py doctor`, which **tests** the real encoders, decoders and throughput rather than assuming them

**macOS privacy:** grant Full Disk Access (or Files and Folders → Removable Volumes) to Claude or to Terminal, or else external drives read as "Operation not permitted". The scan reports this as `unavailable`, with the fix.

## Everyday use
```bash
cine ingest "/Volumes/T7/Shoot_0412"      # or just `cine ingest` → a native folder picker opens
cine search "find a close-up of the watch"
cine report
```
Or tell Claude: *"ingest my shoot folder and plan a 30-second reel from it"*.

Ingest is incremental. Re-running reuses everything whose source is unchanged (matched on size, mtime and a content fingerprint), so the second request on the same footage starts editing immediately.

## Project workspace (originals are never touched)
```
~/CineProjects/<shoot>/
  media.db            index: media, shots, words, segments, audio, sync (+ FTS5 search)
  media_report.md     inventory, project mix, problems and the fix for each
  env.json            measured hardware, codecs, throughput
  cache/proxies/      <id>.mp4: H.264 proxies, 0.5 s GOP, same timeline as the original
  cache/thumbs/ sheets/ frames/ audio/ waveforms/ analysis/
  transcripts/        <id>.json (word timestamps), <id>.txt
  renders/tmp/        intermediates (safe to delete)
  exports/            finals + <name>.render.md quality report (never auto-deleted)
  logs/ingest.log
```
Safety rules, enforced in code (not just written here):
- Every write goes through `Workspace.out()`, which refuses any path outside the project.
- `assert_not_original()` refuses to write over any indexed source.
- Originals are opened read-only.
- `clean` only deletes regenerable cache; `--dry-run` shows what it would free.

## What ingest does (`ingest.py all`)
1. **doctor** (first run): CPU, RAM, GPU, free disk; FFmpeg build; real test encodes for VideoToolbox, NVENC, QSV and VAAPI; real test decodes for the hardware decoders; software codecs (x264, x265, ProRes, DNxHD, AV1, VP9); filters (zscale, tonemap); measured fps for 4K decode, proxy encode and 4K/1080 export.
2. **scan**: walks the folders (hidden files, `._` AppleDouble files and the project itself are skipped) and probes every file. Per clip it records:
   - container, codec/profile, bit depth, display resolution after rotation, SAR/DAR
   - nominal vs average fps, with **VFR measured** from real frame durations (not guessed from metadata)
   - bitrate, duration, audio streams (codec, channels, sample rate, language)
   - HDR (PQ, HLG, Dolby Vision side data), primaries/transfer/matrix/range
   - rotation, interlacing, timecode, camera make/model, creation time
   - a **log-profile guess**: from metadata first, then a pixel heuristic, labelled as such
   - a **decode test at head and tail**, which catches truncated or damaged files that still probe fine
3. **proxies**, only when they help (see below).
4. **audio**: 16 kHz analysis WAV, EBU R128 loudness/LRA/true peak, speech regions (Silero VAD), noise floor and SNR, silences, loud transients, a music likelihood with BPM and beats, a waveform PNG, and Whisper word-level transcripts. Transcription runs only where speech exists; times are re-based onto the video clock using the audio/video start offset.
5. **sync**: separate recorder audio is aligned to camera scratch audio by onset-envelope cross-correlation (5 ms resolution, sub-sample refined), with a confidence score. Low confidence → treated as music/VO, never force-synced.
6. **visual analysis** (`footage.py`): see below.
7. **index + contact sheets + report**.

## Proxy policy (automatic, configurable)
A proxy is made when the original is **any** of:
- above 1080p
- a heavy codec at ≥1080p (HEVC, ProRes, DNx, AV1, VP9…)
- above 40 Mb/s
- VFR, HDR, interlaced, >8-bit at ≥1080p, or a long clip

Otherwise the original is used directly: **no needless transcode**.

Settings:
- `--quality fast|balanced|high|WxH` gives 720p, 1080p, 1440p or a custom size. The default is 1080p.
- If the disk won't fit the proxies, it drops to 720p automatically.
- Codec: H.264 yuv420p, 0.5 s GOP, no B-frames (instant scrubbing, exact seeks). It uses a verified hardware encoder when one exists and falls back to software if that encoder fails mid-run.
- HDR is tone-mapped to SDR **only in the proxy**.
- **Timestamp mapping is identity.** A proxy at time *t* shows the original's frame at time *t*. VFR sources are conformed to CFR *by timestamp*, so sync holds. An edit decided on proxies renders from the originals with the same numbers.

## Visual analysis without uploading video
Local decode of a 256-px analysis stream, with sampling that adapts to length: 10 fps up to 2 min, 6 fps up to 15 min, 3 fps beyond.
- **Cuts:** HSV-histogram distance with an adaptive threshold, then **refined to the exact frame** by decoding just that ±1-sample window at full rate.
- **Camera movement:** KLT feature tracking + RANSAC similarity transform per sample. That gives pan (which way the view travels), tilt, push-in/pull-out, roll, and a handheld shake measure.
- **Subject motion:** the residual after the camera move, including the direction it travels.
- **Lighting per shot:** median luma, contrast, warmth, saturation, clipping and crush, mapped to labels (low-key, high-key, flat, contrasty, warm, cool, vivid…).
- **Sharpness:** Laplacian variance, ranked across the project.
- **Representative stills:** 1 for a short static shot, up to 5 for long or moving shots. Taken frame-accurately from the proxy (480 px).
- **People and shot size** (ECU…EWS) from MediaPipe pose landmarks on the hero still. This works even with faces turned away.
- **Duplicates:** 64-bit dHash on hero stills.
- **Quality score:** sharpness rank, exposure, stability, smooth camera motion, contrast.
- **Contact sheets** (24 tiles, each labelled with its shot id) plus a project overview sheet.
- **Close inspection:** `ingest.py frames CLIP --at 12.4 [--to 14 --n 6]` pulls full-resolution stills from the **original**, using a two-stage frame-accurate seek and tone-mapping for HDR.

**Measured vs described.**
- Measured, by local code: everything in the list above.
- Described, by Claude looking at the sheets: subjects, objects, location, mood, action. Claude writes these into the index with `footage.py annotate`.
- `footage.py todo` lists shots that still have no description.

Until shots are described, a search for an *object* ("the watch") can only match filenames and transcripts, and the search **says so**. It doesn't pretend.

## Search
`footage.py search "…"` combines FTS5/BM25 over descriptions, tags and transcripts with intent rules on the measured fields:
- close-up → ECU/CU
- left to right → pan-right or a subject moving right
- lonely → ≤1 person, wide or no-person, cool/dark/low-key, low motion
- cinematic → quality score plus a smooth camera move plus contrast
- strongest opening → score, contrast, extreme sizes, motion

*"…matches the line about working in silence"* first finds that line in the transcripts (file and timecode), then ranks b-roll for it and excludes the speaking shot itself. Every result gives the **original file path and timecodes**.

## Resolution vocabulary (never mixed up)
| Term | What it is | Example |
|---|---|---|
| Original | The camera file, untouched | 3840×2160 HEVC 10-bit HLG |
| Analysis | Decoded on the fly for measurement | 256 px wide |
| Proxy | Viewing/scrubbing copy | 1080p H.264 SDR |
| Timeline | The frame the edit is built in | 1080×1920 or 2160×3840 at 30 fps |
| Export | The delivered file | `1080_vertical`, `4k_vertical`, `4k_landscape`, `hdr_hlg_*` |

`conform.py` renders the edit **from the originals**:
- frame-accurate in/out points
- crop/reframe planned from the original's display size
- HDR→SDR tone-map, or a true HLG export
- deinterlace, and fps conform by timestamp
- a ProRes 422 HQ 10-bit mezzanine, then the export encode
- synced recorder audio can replace the camera scratch track

It writes `<export>.render.md` with every clip's real source format and scale factor. **If a request would upscale, it stops and says so.** For example, a 4K vertical cropped from 4K landscape is only 1215 px wide. Choose `1080_vertical` (native) or pass `--allow-upscale`. Nothing is lowered silently.

## True RAW vs "big video"
**True camera RAW** is undebayered sensor data: BRAW, R3D, ARRIRAW, Canon Cinema RAW Light, Nikon N-RAW, ProRes RAW, CinemaDNG. FFmpeg cannot debayer these (CinemaDNG partly). Ingest flags them as `raw_unsupported` and gives the vendor-tool export recipe: Resolve or the vendor app → ProRes 422 HQ or 4444, keeping log and timecode. The rest of the batch carries on.

**Not RAW** (all fully supported): 4K H.264/HEVC, ProRes 422/4444, high-bitrate All-Intra, Apple Log or S-Log in HEVC/ProRes. This is *log-encoded video*, not RAW.

## Error handling (each file gets a status, a cause and the fastest fix; the batch continues)
- `corrupt`: missing moov atom (interrupted recording or incomplete copy) → re-copy, or use `untrunc` with a healthy reference clip. Also 0-byte files, non-media files with a video extension, and decode errors at both head and tail.
- `warn`: playable, but VFR, HDR, rotation, interlace, partial damage (a decode error at head *or* tail; the readable range stays usable) or no audio. Most of these are handled automatically.
- `unavailable`: path missing or permission denied → the macOS privacy fix.
- `raw_unsupported`: the vendor export recipe.
- Proxy or hardware failure → falls back to software, or analyzes the original. Low disk → 720p proxies, or no proxies.

## Speed (15-minute compatibility)
The work is split into stages:
- **ingest** (one-time per clip, cached)
- **analysis** (one-time, cached)
- **creative planning** (seconds)
- **edit/graphics**
- **render**
- **QC**

Ingest a shoot as soon as it's copied, *before* asking for an edit; the edit request then only pays for planning and rendering. `ingest.py estimate --export 4k --seconds 30` predicts each stage from the throughput **measured on your machine**. If the total is over 15 minutes it says so, with the options:
- 720p proxies
- render 1080p for approval, then 4K
- fewer graphics windows
- hardware encoding

## Not supported (stated, not faked)
- **Speaker diarization** (who is speaking): no model installed. pyannote needs a Hugging Face token; add it if you need multi-speaker labels.
- **Semantic image search without descriptions:** there is no CLIP/vision-embedding model in this build, so object queries depend on Claude's annotations.
- **Hardware encode on your Mac** (VideoToolbox): coded and auto-detected by `doctor`, but not exercised in the Linux test container. `doctor` proves it on your machine before it's used.
