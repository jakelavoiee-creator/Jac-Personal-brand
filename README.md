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

### `festival-vj`: seamless beat-locked club visuals from one image

Turns one starting image into a pack of seamless VJ loops (GLSL shader → headless browser → FFmpeg) for LED walls.
Each loop is locked to the beat (16 bars at 128 BPM = exactly 1800 frames at 60 fps), and frame N equals frame 0, so it loops with no seam.
Everything is free and runs locally.

**Windows setup (once):** in PowerShell, from this folder:
```powershell
powershell -ExecutionPolicy Bypass -File vj\setup-windows.ps1
```
This installs Node.js LTS + FFmpeg via winget and runs `npm install`, then a health check. Frames render through Microsoft Edge on your GPU.

**Make a loop:** put your image in `vj\input\`, then:
```powershell
node .claude/skills/festival-vj/scripts/vj.js preview --look 01-deep-groove --image vj/input/stage.jpg   # watch it live
node .claude/skills/festival-vj/scripts/vj.js render  --look 01-deep-groove --image vj/input/stage.jpg   # -> vj\out\*.mp4
```
Or just ask Claude: "render look 01 from my image at 4K" / "build look 06, the kaleidoscope drop".
The 10-look pack plan is in `.claude/skills/festival-vj/references/look-bible.md`.
