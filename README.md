# Jac-Personal-brand

## Skills

### `youtube-watch`: Claude can watch, learn from, and clip videos

Lets Claude Code search YouTube, watch any video (transcript + timestamped frames + contact sheets), cut clips/stills/GIFs, and turn tutorials into new reusable skills.

**Setup**: run `bash setup.sh` (installs packages, checks everything, tests YouTube access). Manual equivalent:
```bash
brew install ffmpeg          # or: apt install ffmpeg
pip install yt-dlp           # downloads + captions
pip install faster-whisper   # optional: transcribe videos without captions
export GEMINI_API_KEY=...    # optional: free key from aistudio.google.com/apikey, enables `ask` + transcribing caption-less videos
```

**Use it**: just talk to Claude in this repo:
- "Watch https://youtu.be/... and break down the hook and structure"
- "Clip 1:20–1:45 from that video as a vertical reel"
- "Learn how to color-grade in DaVinci Resolve from YouTube and make it a skill"

Or run the script directly:
```bash
python3 .claude/skills/youtube-watch/scripts/yt.py search "claude code skills" -n 5
python3 .claude/skills/youtube-watch/scripts/yt.py watch "https://youtu.be/VIDEO_ID"
python3 .claude/skills/youtube-watch/scripts/yt.py clip VIDEO --start 1:20 --end 1:45 --vertical --gif
python3 .claude/skills/youtube-watch/scripts/yt.py frame VIDEO --at 0:42 2:10
python3 .claude/skills/youtube-watch/scripts/yt.py ask "https://youtu.be/VIDEO_ID" "List every tool shown on screen"
```

To use it in every project, copy the folder to `~/.claude/skills/youtube-watch/`.

### `aura-miami-clips`: find and extract speaker clips

Searches YouTube for known people speaking on mindset, entrepreneurship, the higher self, doing what you love, meditation, abundance and manifestation, and finds the strongest moments. It extracts each one as a **clean 9:16 clip**: the crop follows the speaker's face, captions are burned in, and nothing else is added. Requires `youtube-watch`.

```bash
pip install yt-dlp "opencv-python-headless<5"
S=.claude/skills/aura-miami-clips/scripts
python3 $S/clips.py hunt --theme do-what-you-love                  # search YouTube
python3 $S/clips.py scan URL1 URL2 --theme do-what-you-love         # rank moments from captions
python3 $S/clips.py extract "https://www.youtube.com/watch?v=uL2ztWv70wE" \
  --start 11:17 --end 12:01 --preview                              # clean clip + captions
```
Options: `--frame original` keeps source framing; `--no-captions` gives the raw cut.

### `reel-director`: edit raw talking-head clips in a studied reference style

Built from a frame-by-frame, sound-by-sound breakdown of a reference reel (`references/reference-breakdown.md`). It turns a raw clip into a reel with:
- silence jump cuts
- wide/medium/tight digital punch-ins that track the face
- 2–3-word captions
- an SFX hit on framing changes
- the signature **flash hook**: snap punch-in, then an audio vacuum, then a white body-silhouette strobe with a shutter and boom, then a hard cut back to wide. It triggers automatically when you stretch your arms.

```bash
pip install faster-whisper librosa "opencv-python-headless<5" mediapipe pillow numpy   # + ffmpeg
S=.claude/skills/reel-director/scripts
python3 $S/reel.py stretch raw.mp4                                   # find the arm-stretch moment
python3 $S/reel.py edit raw.mp4 --out reel.mp4 --title "Aura Miami"  # full edit + flash hook
python3 $S/reel.py analyze reference.mp4                             # learn from another reel
```
