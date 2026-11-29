#!/usr/bin/env bash
# Creates (or reuses) a private Python venv with the libraries the skill needs.
# Prints the venv's python path on the last line.
set -euo pipefail
VENV="${SHORTS_VENV:-$HOME/.cache/lecture-shorts-venv}"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found. Install it (macOS: brew install ffmpeg)." >&2; exit 1; }
if [ ! -x "$VENV/bin/python" ]; then python3 -m venv "$VENV"; fi
"$VENV/bin/pip" -q install --disable-pip-version-check "faster-whisper>=1.1" pillow numpy >/dev/null
echo "$VENV/bin/python"
