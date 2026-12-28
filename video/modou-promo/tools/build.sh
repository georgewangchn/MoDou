#!/usr/bin/env bash
# MoDou 墨斗 · 演示视频合成：frames/ + audio/narration.wav -> MP4
set -euo pipefail
cd "$(dirname "$0")/.."

DUR=$(python3 -c "import json;print(json.load(open('audio/narration_timing.json'))['total'])")
OUT="${1:-MoDou_演示视频_1080p.mp4}"

if [ ! -d frames ] || [ -z "$(ls -A frames 2>/dev/null)" ]; then
  echo "frames/ is empty. Run: npm run render"
  exit 1
fi

ffmpeg -y -hide_banner \
  -framerate 30 -start_number 0 -i frames/f%05d.jpg \
  -i audio/narration.wav \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a aac -ar 48000 -ac 2 -b:a 160k \
  -t "$DUR" -movflags +faststart \
  "$OUT"

echo "wrote $OUT"
ffprobe -v error -show_entries format=duration,size -of default=nw=1 "$OUT"
