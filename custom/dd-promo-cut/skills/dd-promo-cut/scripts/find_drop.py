"""Find the music drop / strongest onset from RMS loudness jumps (numpy + ffmpeg only, no librosa).
Usage: python find_drop.py <audio> [--bpm 120] [--phase 0] [--cut <main cut s>] [--json out.json]
- RMS in 2048-sample frames, hop 512 at 22.05 kHz (~23 ms), in dBFS.
- onset  = largest single rise of RMS dB over ~93 ms (a hit).
- drop   = largest rise of mean RMS dB from the 2 s before to the 2 s after (a section change: the groove comes in).
Both are reported raw and snapped to the beat grid. With --cut it reports the offset of the main cut from the drop."""
import sys, json, argparse, subprocess, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('audio'); ap.add_argument('--bpm', type=float, default=120); ap.add_argument('--phase', type=float, default=0.0)
ap.add_argument('--cut', type=float); ap.add_argument('--json'); ap.add_argument('--win', type=float, default=2.0)
a = ap.parse_args(); SR, N, H = 22050, 2048, 512
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.audio, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
nf = 1 + max(0, (len(x) - N) // H)
rms = np.sqrt(np.array([np.mean(x[i * H:i * H + N] ** 2) for i in range(nf)]) + 1e-12)
db = 20 * np.log10(rms); t = (np.arange(nf) * H + N / 2) / SR
k = 4  # ~93 ms
rise = np.zeros_like(db); rise[k:] = db[k:] - db[:-k]
skip = int(0.3 * SR / H)  # ignore the fade-in from digital silence
on_i = skip + int(np.argmax(rise[skip:])); onset = float(t[on_i] - k * H / SR / 2)
w = int(a.win * SR / H); sec = np.full_like(db, -np.inf)
for i in range(max(w, skip), nf - w): sec[i] = db[i:i + w].mean() - db[i - w:i].mean()
dr_i = int(np.argmax(sec)); drop = float(t[dr_i])
P = 60 / a.bpm; snapb = lambda v: a.phase + round((v - a.phase) / P) * P
top = sorted(range(skip, nf), key=lambda i: -rise[i])
peaks = []
for i in top:
    if all(abs(t[i] - t[j]) > 0.4 for j in peaks): peaks.append(i)
    if len(peaks) == 5: break
res = {'audio': a.audio, 'duration_s': round(len(x) / SR, 3),
       'onset_s': round(onset, 3), 'onset_rise_db': round(float(rise[on_i]), 2), 'onset_beat_s': round(snapb(onset), 3),
       'drop_s': round(drop, 3), 'drop_section_gain_db': round(float(sec[dr_i]), 2), 'drop_beat_s': round(snapb(drop), 3),
       'top_onsets': [[round(float(t[i]), 3), round(float(rise[i]), 2)] for i in peaks]}
if a.cut is not None:
    res['main_cut_s'] = a.cut; res['cut_minus_drop_beat_s'] = round(a.cut - snapb(drop), 3)
    res['cut_minus_drop_beats'] = round((a.cut - snapb(drop)) / P, 2)
print(json.dumps(res, indent=1))
if a.json: json.dump(res, open(a.json, 'w'), indent=1)
