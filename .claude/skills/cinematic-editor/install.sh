#!/usr/bin/env bash
# Installs what the cinematic-editor media system needs, on the machine where your footage lives.
set -e
OS="$(uname -s)"
if ! command -v ffmpeg >/dev/null; then
  if [ "$OS" = Darwin ]; then command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }; brew install ffmpeg
  elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y ffmpeg libegl1 libgles2
  else echo "Install FFmpeg 6+ for your OS: https://ffmpeg.org/download.html"; exit 1; fi
fi
python3 -m pip install --user -r "$(dirname "$0")/requirements.txt"
mkdir -p "$HOME/CineProjects"
ln -sf "$(cd "$(dirname "$0")" && pwd)/bin/cine" "$HOME/.local/bin/cine" 2>/dev/null || true
python3 "$(dirname "$0")/scripts/ingest.py" doctor --project "$HOME/CineProjects/_doctor"
echo; echo "Ready. Try:  cine ingest \"/Volumes/YourDrive/Shoot\"   (or just: cine ingest  -> folder picker)"
