"""Whisper pass with word timestamps (faster-whisper, CPU, int8).

Usage: python transcribe.py <audio> [model=small] [compute=float32] > whisper.json
Audio is decoded with ffmpeg into a float32 array. That avoids the faster-whisper 1.2.x +
PyAV 19 crash (`open() got an unexpected keyword argument 'metadata_errors'`).
compute defaults to float32: on this box int8 has silently returned zero segments (2026-11-29 PM),
so an empty result is retried in float32 and the script exits non-zero if it is still empty.
"""
import json
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

src = sys.argv[1]
model = sys.argv[2] if len(sys.argv) > 2 else "small"
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, dtype=np.float32)
compute = sys.argv[3] if len(sys.argv) > 3 else "float32"

def run(ct):
    m = WhisperModel(model, device="cpu", compute_type=ct)
    segs, _info = m.transcribe(audio, language="en", word_timestamps=True, beam_size=5, vad_filter=False)
    return [{"start": s.start, "end": s.end, "text": s.text.strip(),
             "words": [{"w": w.word, "s": w.start, "e": w.end} for w in s.words]} for s in segs]

out = run(compute)
if not out and compute != "float32":
    print(f"{compute} returned no segments; retrying in float32", file=sys.stderr)
    out = run("float32")
if not out:
    sys.exit("Whisper returned no segments. Check the audio before going on.")
json.dump(out, sys.stdout, indent=1)
