#!/usr/bin/env bash
# Cinematic Editor + Cine Studio installer (macOS / Linux). Safe to re-run: it only adds what is missing.
#   1. FFmpeg (Homebrew on macOS)            2. Python 3.10-3.12 venv in ~/.cine/venv with the analysis libraries
#   3. the skill into ~/.claude/skills/cinematic-editor (so every Claude Code session can use it)
#   4. a verified tool/hardware check (doctor)
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"; OS="$(uname -s)"; VENV="$HOME/.cine/venv"; DEST="$HOME/.claude/skills/cinematic-editor"
say() { printf "\n\033[1m%s\033[0m\n" "$*"; }

say "1/4 FFmpeg"
if ! command -v ffmpeg >/dev/null; then
  if [ "$OS" = Darwin ]; then
    if ! command -v brew >/dev/null; then echo "Homebrew is needed once. Paste this in Terminal, then run this installer again:"
      echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'; exit 1; fi
    brew install ffmpeg
  elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y ffmpeg libegl1 libgles2
  else echo "Install FFmpeg 6+ (https://ffmpeg.org/download.html) and run again."; exit 1; fi
fi
ffmpeg -version | head -1

say "2/4 Python environment"
PY=""
for c in python3.12 python3.11 python3.10; do command -v $c >/dev/null && { PY=$c; break; }; done
if [ -z "$PY" ] && [ "$OS" = Darwin ] && command -v brew >/dev/null; then brew install python@3.12 && PY=python3.12; fi
[ -z "$PY" ] && PY=python3        # MediaPipe wheels exist for 3.10-3.12; other versions run without pose/matte features
if [ ! -x "$VENV/bin/python" ]; then "$PY" -m venv "$VENV"; fi
"$VENV/bin/python" -m pip install -q --upgrade pip
"$VENV/bin/python" -m pip install -q numpy scipy opencv-python-headless soundfile librosa faster-whisper
"$VENV/bin/python" -m pip install -q mediapipe || echo "note: MediaPipe unavailable for $("$VENV/bin/python" -V); shot sizes/person matte disabled, everything else works"

say "3/4 Install the skill for Claude Code"
mkdir -p "$HOME/.claude/skills"
if [ "$SRC" != "$DEST" ]; then
  if command -v rsync >/dev/null; then rsync -a --delete --exclude __pycache__ "$SRC/" "$DEST/"; else rm -rf "$DEST"; cp -R "$SRC" "$DEST"; fi
fi
chmod +x "$DEST/bin/cine" "$DEST/Cine Studio.command" 2>/dev/null || true
mkdir -p "$HOME/.local/bin"; ln -sf "$DEST/bin/cine" "$HOME/.local/bin/cine"
echo "installed: $DEST"

say "4/4 Verify tools and hardware (real test encodes)"
mkdir -p "$HOME/CineProjects/Studio"
"$VENV/bin/python" "$DEST/scripts/ingest.py" doctor --project "$HOME/CineProjects/Studio"
say "Done. Start Cine Studio by double-clicking 'Cine Studio.command' (or run: cine studio)."
