#!/usr/bin/env bash
# Render a motion-graphics scene (HTML + GSAP) to MP4 with HyperFrames. Works offline after the first npm install.
# Usage: motion/render.sh <scene-folder> <out.mp4> [hyperframes render options]
# New scene: copy motion/title-card to motion/<name> and edit its index.html.
set -euo pipefail
OUT=$(realpath -m "$2"); SCENE=$1; shift 2
cd "$(dirname "$0")"
[ -f "$SCENE/index.html" ] || { echo "no such scene: motion/$SCENE" >&2; exit 1; }
[ -x node_modules/.bin/hyperframes ] || npm ci --silent --no-audit --no-fund
mkdir -p "$SCENE/assets" "$(dirname "$OUT")"
cp node_modules/gsap/dist/gsap.min.js ../engine/fonts/*.ttf "$SCENE/assets/"
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
# use the browser already on the machine when there is one
[ -z "${HYPERFRAMES_BROWSER_PATH:-}" ] && [ -x /opt/pw-browsers/chromium ] && export HYPERFRAMES_BROWSER_PATH=/opt/pw-browsers/chromium
node_modules/.bin/hyperframes render "$SCENE" -o "$OUT" "$@"
ffprobe -v error -show_entries format=duration -of compact "$OUT"
