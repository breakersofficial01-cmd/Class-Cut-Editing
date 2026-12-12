#!/usr/bin/env bash
# Place a 16:9 clip on a 1080x1920 canvas over a blurred, darkened copy of itself.
# SCALE 1.25 fills more of a phone screen and trims only the slide's side margins (source x ~108..1172).
# Captions go in the band below the video (see projects/*/short.json for matching setup_y / punch_y).
# Usage: engine/vertical.sh <in_16x9.mp4> <out_9x16.mp4> [video_top_y=380] [scale=1.25]
set -euo pipefail
IN=$1; OUT=$2; TOP=${3:-380}; S=${4:-1.25}
ffmpeg -v error -y -i "$IN" -filter_complex "
[0:v]split[a][b];
[a]scale=-2:1920,crop=1080:1920,boxblur=40:3,eq=brightness=-0.38:saturation=0.7[bg];
[b]scale=trunc(1080*$S/2)*2:-2,crop=1080:ih[fg];
[bg][fg]overlay=0:$TOP,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -crf 14 -preset medium \
  -c:a copy -movflags +faststart "$OUT"
