#!/usr/bin/env bash
# Double-click on macOS: installs on first run (FFmpeg, Python libs, the skill), then starts Cine Studio and opens it.
cd "$(dirname "$0")"
VENV="$HOME/.cine/venv"; DEST="$HOME/.claude/skills/cinematic-editor"
if [ ! -x "$VENV/bin/python" ] || [ ! -f "$DEST/scripts/studio.py" ] || ! command -v ffmpeg >/dev/null; then
  echo "First run: installing (a few minutes, once)…"; bash ./install.sh || { echo; read -n1 -p "Install stopped. Press a key to close."; exit 1; }
fi
# always refresh the installed copy from this download, so a newer download takes effect immediately
if [ "$(pwd -P)" != "$(cd "$DEST" 2>/dev/null && pwd -P)" ]; then rsync -a --delete --exclude __pycache__ --exclude styles ./ "$DEST/" 2>/dev/null || true; fi
PORT=8765
if curl -s "http://localhost:$PORT/api/state" >/dev/null 2>&1; then open "http://localhost:$PORT/" 2>/dev/null || xdg-open "http://localhost:$PORT/"; exit 0; fi
echo "Cine Studio → http://localhost:$PORT/   (keep this window open while you work; close it to stop)"
exec "$VENV/bin/python" "$DEST/scripts/studio.py" --project "${CINE_PROJECT:-$HOME/CineProjects/Studio}" --port $PORT
