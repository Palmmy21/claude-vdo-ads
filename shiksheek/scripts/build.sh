#!/usr/bin/env bash
# Builds the ShikSheek ad (1080x1920, 30fps, H.264 + AAC) -> output/shiksheek-ad-30s.mp4
# If a human voiceover exists at voice/voiceover.wav (any format ffmpeg reads, timed to the
# 30s cut — see "voice" in src/timeline.js) it is mixed in and the music ducks under it,
# producing output/shiksheek-ad-30s-voiceover.mp4 instead.
set -euo pipefail
cd "$(dirname "$0")/.."
export NODE_PATH="${NODE_PATH:-$(npm root -g)}"

FRAMES=build/frames
mkdir -p "$FRAMES" output
find "$FRAMES" -name 'f*.jpg' -delete

OUT=output/shiksheek-ad-30s.mp4
[[ -f voice/voiceover.wav ]] && OUT=output/shiksheek-ad-30s-voiceover.mp4

echo "▶ rendering frames"
node scripts/render.cjs "$FRAMES"
echo "▶ synthesising music + sfx"
python3 scripts/make_audio.py build/audio.wav
echo "▶ encoding"
ffmpeg -loglevel error -y -framerate 30 -i "$FRAMES/f%05d.jpg" -i build/audio.wav \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart \
  "$OUT"
ffmpeg -loglevel error -y -ss 9.9 -i "$OUT" -frames:v 1 -q:v 2 output/cover.jpg
echo "✔ $OUT"
