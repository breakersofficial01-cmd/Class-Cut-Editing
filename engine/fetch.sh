#!/usr/bin/env bash
# Get a video from Google Drive, YouTube / any site yt-dlp supports, or a local path, and check it is a video.
# Usage: engine/fetch.sh <drive-link | file-id | web-link | local-path> <out.mp4>
#        engine/fetch.sh --list <drive-folder-link | folder-id>      # names and ids of the files in a folder
# Drive items must be shared as "Anyone with the link can view".
set -euo pipefail
if [ "${1:-}" = "--list" ]; then
  ID=$(echo "$2" | sed -nE 's#.*/folders/([A-Za-z0-9_-]+).*#\1#p'); [ -z "$ID" ] && ID=$2
  exec python3 -I -c "import sys, gdown
for f in gdown.download_folder(id=sys.argv[1], skip_download=True, quiet=True) or sys.exit('ERROR: cannot read the folder (is it shared with anyone with the link?)'):
    print(f.id, f.path, sep='\t')" "$ID"
fi
SRC=$1; OUT=$2
mkdir -p "$(dirname "$OUT")"
if [ -f "$SRC" ]; then cp "$SRC" "$OUT"
elif [[ "$SRC" == http* && "$SRC" != *drive.google.com* && "$SRC" != *drive.usercontent.google.com* ]]; then
  if ! yt-dlp --no-playlist -q -f "bv*[height<=1080]+ba/b" -S ext:mp4:m4a --merge-output-format mp4 \
       --force-overwrites -o "$OUT" "$SRC"; then
    echo "ERROR: the site refused the download. YouTube blocks cloud servers, so ask the user for a Drive link" >&2
    echo "       (Anyone with the link) or have Muse put the cut ranges in the Drive folder (see CLAUDE.md)." >&2
    exit 1
  fi
else
  ID=$(echo "$SRC" | sed -nE 's#.*/d/([A-Za-z0-9_-]+).*#\1#p; s#.*[?&]id=([A-Za-z0-9_-]+).*#\1#p' | head -1)
  [ -z "$ID" ] && ID=$SRC
  curl -sSL -o "$OUT" "https://drive.usercontent.google.com/download?id=$ID&export=download&confirm=t"
fi
if ! ffprobe -v error "$OUT" >/dev/null 2>&1; then
  if grep -qi "sign-in\|Sign in" "$OUT" 2>/dev/null; then
    echo "ERROR: Drive returned a sign-in page. The file is private: ask the user to set sharing to 'Anyone with the link can view'." >&2
  else
    echo "ERROR: downloaded file is not a video." >&2
  fi
  exit 1
fi
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,r_frame_rate,sample_rate -of compact "$OUT"
