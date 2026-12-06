#!/usr/bin/env bash
# Final pass for every cut: H.264 High yuv420p + AAC 48 kHz, audio normalised to -16 LUFS (TP -1.5).
# Usage: bash final_encode.sh <video-in.mp4> <vo.wav> <out.mp4> <duration_s>
# The video's own audio is ignored; the mastered VO is muxed so every cut has identical loudness.
set -euo pipefail
IN="$1"; VO="$2"; OUT="$3"; DUR="$4"
ffmpeg -v error -y -i "$IN" -i "$VO" -map 0:v -map 1:a -t "$DUR" \
  -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 30 -movflags +faststart \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a aac -b:a 192k -ar 48000 "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,pix_fmt,r_frame_rate -of compact "$OUT"
ffmpeg -hide_banner -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E '^\s+(I|Peak):'
