---
name: tjr-clips
description: TJR clipping campaign (Content Rewards / Reach). Pull TJR's latest YouTube videos and streams, find the best 15-60s moments, cut 9:16 clips with word-highlight captions and a hook title, write #TJR captions, and output a posting manifest. Use for "TJR clips", "clip TJR", "today's TJR batch", "Reach / Content Rewards clips".
---

# TJR Clips

## North star
Trading-floor energy: loud, confident, funny, and always on TJR's side. Every clip makes a viewer think "I need to send this to my trading friend" within 2 seconds.

## The look (locked)
- **Hook title:** Anton font, black text on a white box, top of frame for the whole clip, one `*word*` highlighted in money green `#00E676`. 3 to 8 words. It pops in during the first 150ms.
- **Captions:** Montserrat Black in ALL CAPS, 1 to 3 words at a time, white with a heavy black outline. The active word turns green and pops. Captions sit just below the face and clear the platform UI. Swear words are masked on screen (`F*CK`), and the audio is left as is.
- **Framing:** `"layout": "face"` uses a face-tracked 9:16 crop (podcasts, talking head). `"layout": "fit"` shows the full 16:9 frame over its own blurred fill (charts, streams with a facecam).
- **Audio** is normalized to -14 LUFS. The cover is this clip's own frame with the hook, so it always matches and never repeats.
- **Nothing else is added:** no logos, watermarks, music, AI visuals or channel names.

## Source quality (locked)
1080p or 4K sources only. Anything lower is rejected, never upscaled. Export is always 1080×1920 (the max TikTok, Shorts and Reels serve), so 4K sources get downscaled sharp.

## Pipeline
`T=.claude/skills/tjr-clips/scripts/tjr.py`. Outputs go to `./tjr-clips/`.
1. `python3 $T pull` lists the latest uploads and streams from @TJRTrades and @TRichesTrades and writes `sources.json`.
2. `python3 $T scan` reads captions only, ranks windows and writes `moments.md`. For better picks per video, use `python3 .claude/skills/youtube-watch/scripts/yt.py ask URL "List the 8 funniest / most quotable 20-50s standalone moments of TJR with exact mm:ss start/end and the verbatim first line"` (needs GEMINI_API_KEY).
3. **Judge** every candidate against the bar below. Confirm the in and out points on the transcript, so the clip starts on the hook line and ends on the landing.
4. Write `tjr-clips/picks-YYYY-MM-DD.json`:
   ```json
   [{"src": "https://www.youtube.com/watch?v=ID", "start": "12:03.4", "end": "12:41.0", "layout": "face",
     "hook": "Why *99%* of traders lose", "yt_title": "Why 99% of traders lose it all",
     "caption": "He said what every trader needs to hear 😳\n\n#TJR #trading #daytrading #futures"}]
   ```
5. `python3 $T check picks.json` enforces the rules: #TJR, 15-60s, English only, no negative framing.
6. `python3 $T cut picks.json` writes `tjr-clips/<date>/` with the `.mp4` files, `.cover.jpg` files, `CLIPS.md` and `manifest.csv` (which has posting and submission columns).
7. Check each preview strip in `.work/` (face centered, captions clear, first and last words intact) before handing over.

## Selection bar (every point must pass)
1. TJR is on screen or clearly speaking for most of the clip.
2. The first spoken line hooks within 2 seconds.
3. It stands alone and is about one idea.
4. It is funny, quotable, a reaction, or a big-stakes moment.
5. It makes TJR look good. Reject drama, beef, "exposed" framing, or anything out of context.
6. It has no sponsor reads, promo codes or Discord pitches.

## Campaign rules (one strike = permanent ban)
- Every caption includes #TJR.
- English on-screen text and captions only.
- No logos, reposts, collabs, botting or AI-generated content.
- Use a unique cover per clip.
- Payout: $0.65 per 1K views, minimum $3.25, maximum $500 per clip, after 5K views and approval.
- Submit each link in Content Rewards **within 30 minutes of posting**.
