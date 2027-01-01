#!/usr/bin/env bash
# One-time setup for a fresh Claude Code cloud session. Idempotent; safe to re-run.
# Usage: bash engine/setup.sh [--model]     --model also downloads the Bangla speech model now
# Bangla fonts and the emoji font are in the repo, so nothing has to be installed for them.
# Needs network: package registries (pip/apt), drive.google.com + drive.usercontent.google.com,
# huggingface.co + us.aws.cdn.hf.co (speech model). These are allowed on the user's Default environment.
set -uo pipefail
cd "$(dirname "$0")"

echo "== python packages (engine/requirements.txt)"
python3 -c "import faster_whisper, fontTools, brotli, cv2, numpy, PIL, yt_dlp, gdown" 2>/dev/null \
  || pip install -q -r requirements.txt 2>&1 | grep -v WARNING
python3 -c "import faster_whisper, fontTools, brotli, cv2, numpy, PIL, yt_dlp, gdown" || { echo "FAILED: python packages"; exit 1; }

echo "== tools"
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  apt-get update -q >/dev/null 2>&1; apt-get install -y -q ffmpeg >/dev/null 2>&1
fi
for t in ffmpeg ffprobe; do command -v $t >/dev/null || { echo "MISSING: $t"; exit 1; }; done

if [ "${1:-}" = "--model" ]; then
  echo "== speech model (3 GB, too big for GitHub; kept in ~/.cache/huggingface)"
  HF_HUB_DISABLE_XET=1 python3 -c "from faster_whisper import download_model; print(download_model('large-v3'))" || exit 1
fi

echo "== house fonts (Li Ador Noirrit, licensed - not stored in git; owner re-uploads each session)"
# auto-install from chat uploads (file names like <id>-Li_Ador_Noirrit_Bold_Italic.ttf)
for up in /root/.claude/uploads/*/*; do
  b=$(basename "$up" | tr '[:upper:]' '[:lower:]' | tr ' -' '__')
  case "$b" in
    *li_ador_noirrit_bold_italic*.ttf)       cp "$up" fonts/LiAdorNoirrit-BoldItalic.ttf ;;
    *li_ador_noirrit_extralight_italic*.ttf) cp "$up" fonts/LiAdorNoirrit-ExtraLightItalic.ttf ;;
    *li_ador_noirrit_italic*.ttf)            cp "$up" fonts/LiAdorNoirrit-Italic.ttf ;;
  esac
done 2>/dev/null
missing=0
for f in LiAdorNoirrit-BoldItalic.ttf LiAdorNoirrit-Italic.ttf LiAdorNoirrit-ExtraLightItalic.ttf; do
  [ -f fonts/$f ] || { echo "  MISSING fonts/$f"; missing=1; }
done
if [ $missing = 1 ]; then
  echo "  -> Ask the user to upload the three Li Ador Noirrit .ttf files (Bold Italic, Italic, ExtraLight Italic),"
  echo "     then copy them to engine/fonts/ with the names above. Do NOT substitute another font silently."
else
  echo "  ok"
fi
echo "setup done"
