#!/usr/bin/env bash
# Voiceover: piper TTS with a license-checked voice, then master for video.
# Usage: bash make_vo.sh <voice.onnx> <tts-input.txt> <out-dir> [length_scale=1.05] [lead_ms=600] [tail_s=2.6]
# Needs: piper-tts in the active Python env (see REQUIREMENTS.md), ffmpeg on PATH.
set -euo pipefail
VOICE="$1"; TXT="$2"; OUT="$3"; LS="${4:-1.05}"; LEAD="${5:-600}"; TAIL="${6:-2.6}"
CARD="${VOICE%.onnx}.MODEL_CARD"
[ -f "$CARD" ] || { echo "Missing $CARD next to the voice. Download the voice's MODEL_CARD and read its dataset license first." >&2; exit 2; }
if grep -qiE -- 'by-nc|non-?commercial|-nc-' "$CARD"; then
  echo "Voice dataset is non-commercial (see $CARD). Pick another voice (e.g. en_US-ljspeech-high, public domain)." >&2; exit 3
fi
mkdir -p "$OUT"
tr '\n' ' ' < "$TXT" > "$OUT/tts-one.txt"
python -m piper -m "$VOICE" -i "$OUT/tts-one.txt" -f "$OUT/vo-raw.wav" --sentence-silence 0.35 --length-scale "$LS"
ffmpeg -v error -y -i "$OUT/vo-raw.wav" \
  -af "adelay=${LEAD}:all=1,highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=${TAIL},aresample=48000" \
  -ac 2 -c:a pcm_s16le "$OUT/vo.wav"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/vo.wav" | xargs printf 'vo.wav duration: %s s\n'
