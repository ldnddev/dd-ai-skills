#!/usr/bin/env bash
# Promo audio: VO (own track, unchanged) on top of the synthesised music bed, ducked under speech.
# Usage: bash mix_music.sh <vo.wav> <music.wav> <out.wav> <duration_s>
# 1) music normalised to about -20 LUFS on its own (separate pass: loudnorm inside the sidechain graph truncated the tail)
# 2) sidechain keyed by the VO pulls the music down about 7-9 dB while anyone speaks (music sits ~10 dB under the VO)
# final_encode.sh then normalises the whole mix to -16 LUFS (TP -1.5).
set -euo pipefail
VO="$1"; MU="$2"; OUT="$3"; DUR="$4"; TMP="$(dirname "$OUT")/music-norm.wav"
ffmpeg -v error -y -i "$MU" -af "loudnorm=I=-20:TP=-6:LRA=11,aresample=48000,aformat=channel_layouts=stereo,apad" -t "$DUR" -c:a pcm_s16le "$TMP"
ffmpeg -v error -y -i "$VO" -i "$TMP" -filter_complex \
 "[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,asplit=2[vo][key];\
  [1:a][key]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=350:makeup=1[duck];\
  [vo][duck]amix=inputs=2:duration=shortest:normalize=0[out]" \
 -map "[out]" -t "$DUR" -c:a pcm_s16le -ar 48000 "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT" | xargs printf 'mix duration: %s s\n'
ffmpeg -hide_banner -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E '^\s+(I|Peak):'
