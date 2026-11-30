# Media ingestion: test report (2026-11-29/30)

**Machine:** Linux container, Intel Xeon 2.1 GHz ×4, 15.7 GB RAM, no GPU, FFmpeg 6.1.1.

**doctor:**
- No working hardware encoders or decoders, so software encoding is used. This was verified by real test encodes, not assumed from the build flags.
- Measured throughput: 4K H.264 decode 155 fps, 4K→1080 proxy encode 67 fps, 4K x264 medium export 10.6 fps, 1080 x264 slow 21 fps.

## Test folder: 15 files, 2.0 GB, cards A/B, nested folders
| File | What it tests | Result |
|---|---|---|
| A001_4K_H264.mp4 | 712 MB, 3840×2160, 100 Mb/s, 60 s; cuts at 20 s and 30 s; synthetic pan at 20–30 s | ok; proxy 1080p; cuts found at 20.000 and 30.000; pan detected as "pan-right (view travels left to right)" |
| A002_4K_ProResHQ.mov | 464 MB ProRes 422 HQ 10-bit, 389 Mb/s, 24-bit PCM | ok; proxy 1080p |
| IMG_0420_HLG.MOV | HEVC Main10 HLG BT.2020, 59.94 fps, rotation 90° (phone portrait) | warn (handled): read as 2160×3840 HLG, rot90; SDR proxy; true HLG 4K vertical export |
| B010 (23.976), B011 (25p VP9 MKV) | mixed frame rates, MKV/VP9 | ok; VP9 proxied; report suggests a 30 fps timeline and warns about judder |
| B012_vfr_screen.mp4 | true VFR (32% irregular frame durations) | warn (handled); proxy conformed to 30 fps by timestamp |
| B013_long_10min.mp4 | 694 MB, 10 min | ok; transcribed (595 s of speech) in 154 s; analysed at 6 fps in 26 s |
| A003_cam_scratch + ZOOM0001_LR.WAV | camera scratch audio + separate recorder audio | sync measured: recorder t0 = camera −1.370 s (truth −1.370), confidence 13.4 |
| music_bed.wav | music, no matching camera audio | correctly *not* synced ("treat as music/VO") |
| C001_interrupted.mp4 | truncated, no moov atom | corrupt → re-copy / `untrunc` advice |
| C002_damaged.mp4 | garbage over the last 65% | warn (partially damaged, readable range usable) |
| C003_empty.mov | 0 bytes | corrupt → re-copy |
| C004_notes.mp4 | text file with an .mp4 extension | corrupt → "not an MP4/MOV file" |
| A004_cam.braw | Blackmagic RAW | raw_unsupported → Resolve → ProRes 422 HQ recipe; the batch continued |

**Full ingest** (scan → proxies → audio + transcripts → sync → analysis → index → sheets): **9.9 min** for 2 GB / 13.6 min of footage on 4 CPU cores. A re-run reuses everything (0 proxies made, 0 s).

## Verification
- **Originals untouched:** sha256 of all 15 files is identical before and after ingest, proxies, analysis and 4 renders.
- **Proxy ↔ original time mapping** (PSNR of the same timestamp):
  - A001 and B011: 50–54 dB with the best match at frame offset 0
  - VFR (synthetic clip where every frame is unique): **360/360** proxy frames show exactly the source frame on screen at that time, and all 259 source frames are kept
- **Render from originals:** a 4K landscape export at 1.0 s matches the original at 22.0 s (clip in-point 21.0) at **55.8 dB**, against 31.5 dB one frame away. So it's frame-accurate.
- **Audio sync in the export:**
  - recorder audio measured at −1.370 s (expected −1.370)
  - camera scratch at 0.000 s
  - the five other camera clips sharing the same audio were also matched to within 0–20 ms of truth (multicam)
- **HDR export:** HEVC Main 10, yuv420p10le, BT.2020 / ARIB STD-B67 tags present.
- **Quality guard:** a 4K-vertical request from 4K landscape stopped with "crop 1216×2160 → 2160×3840 UPSCALE ×1.78". Nothing renders until the user picks a native export or allows upscaling.
- **QC on the 4K export:** 0 fail. It warned that loudness is −30 LUFS and the image is dark. That's correct for an ungraded, unmastered conform: grading and mastering come later in the pipeline.

## Bugs found by the tests and fixed
1. HDR wasn't detected: the ffprobe key is `color_transfer`, not `color_trc`.
2. Camera translation was measured at the image origin instead of the frame centre, so static shots read as pans.
3. Cuts between shots with the same palette were missed. Added a motion-gated pixel-difference spike cue; false cuts on the 10-min clip went from 117 to 0.
4. VFR proxies were conformed to the *average* fps (22), dropping frames. They now use the capture grid (30), verified frame-exact.
5. The proxy cache didn't check proxy settings. Proxies now carry a spec tag, and stale ones rebuild automatically.
6. Shot-size rules overstated closeness (MS read as CU), and a text file with .mp4 got the "missing moov" advice.
7. Search returned look-alike shots for objects nobody had described ("watch"). It now says "no indexed shot contains: watch" and how to fix that.

## Not tested here (stated, not assumed)
- macOS VideoToolbox hardware encode/decode (auto-detected by `doctor` on the user's Mac)
- Real camera Log or RAW files, and Dolby Vision side-data files (the code paths exist; the test media was synthetic)
- Network drives
- Speaker diarization and semantic image embeddings (not installed)
