"""Whisper JSON + script -> captions.srt, captions.vtt, cues.json (word timings for Remotion) + check report.

Usage: python make_captions.py whisper.json script.txt corrections.json <out-dir> [--max-line 40] [--first-start 0.55]

1. Product-name corrections (corrections.json) are applied to Whisper's tokens.
2. Tokens are aligned to the script. Where they match (ignoring case and punctuation) the
   script's spelling and punctuation win, so captions keep the script's commas.
3. Anything that still differs is printed under CHECK. Either Whisper misheard or the voice
   mispronounced it: listen, then retake the VO line or add a correction. Never hand-edit timings.
Stdlib only.
"""
import argparse
import difflib
import json
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("whisper"); ap.add_argument("script"); ap.add_argument("corrections"); ap.add_argument("out")
ap.add_argument("--max-line", type=int, default=40); ap.add_argument("--first-start", type=float, default=0.55)
a = ap.parse_args()

norm = lambda s: re.sub(r"[^0-9a-z]", "", s.lower())
segs = json.load(open(a.whisper))
corr = json.load(open(a.corrections)).get("names", [])
script = open(a.script).read().split()

def tokens(seg):
    out = []
    for w in seg["words"]:
        t = {"w": w["w"].strip(), "s": w["s"], "e": w["e"]}
        if t["w"].startswith("-") and out:  # "to" "-do" -> "to-do"
            out[-1]["w"] += t["w"]; out[-1]["e"] = t["e"]; continue
        out.append(t)
    return out

def apply_names(toks, log):
    for c in corr:
        heard = {norm(h) for h in c["heard"]}
        i = 0
        while i < len(toks):
            for n in range(4, 0, -1):
                span = toks[i:i + n]
                if len(span) == n and norm("".join(x["w"] for x in span)) in heard:
                    tail = re.search(r"[^\w]*$", span[-1]["w"]).group(0)
                    new = c["write"] + tail
                    log.append(f'name: "{" ".join(x["w"] for x in span)}" -> "{new}"')
                    parts = new.split()  # "Try Growth" -> two tokens sharing the span's time
                    st, en = span[0]["s"], span[-1]["e"]; step = (en - st) / len(parts)
                    toks[i:i + n] = [{"w": w, "s": st + k * step, "e": st + (k + 1) * step} for k, w in enumerate(parts)]
                    break
            i += 1
    return toks

log, check = [], []
segtoks = [apply_names(tokens(s), log) for s in segs]
flat = [t for st in segtoks for t in st]
sm = difflib.SequenceMatcher(a=[norm(t["w"]) for t in flat], b=[norm(w) for w in script], autojunk=False)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        for k in range(i2 - i1):
            if flat[i1 + k]["w"] != script[j1 + k]:
                log.append(f'script: "{flat[i1 + k]["w"]}" -> "{script[j1 + k]}"')
                flat[i1 + k]["w"] = script[j1 + k]
    else:
        check.append(f'{op}: heard "{" ".join(t["w"] for t in flat[i1:i2])}" / script "{" ".join(script[j1:j2])}"'
                     f' @ {flat[i1]["s"] if i1 < len(flat) else flat[-1]["e"]:.2f}s')

def wrap(words):
    text = " ".join(w["w"] for w in words)
    if len(text) <= a.max_line: return [words]
    best = None
    for i in range(1, len(words)):
        l1, l2 = " ".join(w["w"] for w in words[:i]), " ".join(w["w"] for w in words[i:])
        if l1.endswith(",") and max(len(l1), len(l2)) <= a.max_line + 4 and min(len(l1), len(l2)) >= 0.6 * max(len(l1), len(l2)):
            return [words[:i], words[i:]]
        sc = max(len(l1), len(l2))
        if best is None or sc < best[0]: best = (sc, [words[:i], words[i:]])
    return best[1]

# One cue per script sentence (Whisper segments can break mid-sentence). A sentence too long for
# two lines is split at the comma nearest its middle, or at the middle word.
def sentences(toks):
    cur = []
    for t in toks:
        cur.append(t)
        if re.search(r"[.!?][\"”’)]*$", t["w"]):
            yield cur; cur = []
    if cur: yield cur

def fit(words):
    if len(" ".join(w["w"] for w in words)) <= 2 * a.max_line: return [words]
    commas = [i + 1 for i, w in enumerate(words[:-1]) if w["w"].endswith(",")]
    mid = len(words) / 2
    cut = min(commas, key=lambda i: abs(i - mid)) if commas else int(mid)
    return fit(words[:cut]) + fit(words[cut:])

cues = []
for sent in sentences(flat):
    for part in fit(sent):
        cues.append({"start": part[0]["s"], "end": part[-1]["e"] + 0.25, "lines": wrap(part)})
cues[0]["start"] = max(cues[0]["start"], a.first_start)  # Whisper's first word is often early
for i in range(len(cues) - 1):
    cues[i]["end"] = min(cues[i]["end"], cues[i + 1]["start"] - 0.05)
cues[-1]["end"] += 1.0

def ts(t, sep):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
lines = lambda c: "\n".join(" ".join(w["w"] for w in ln) for ln in c["lines"])
(out / "captions.srt").write_text("".join(f"{i}\n{ts(c['start'], ',')} --> {ts(c['end'], ',')}\n{lines(c)}\n\n" for i, c in enumerate(cues, 1)))
(out / "captions.vtt").write_text("WEBVTT\n\n" + "".join(f"{ts(c['start'], '.')} --> {ts(c['end'], '.')}\n{lines(c)}\n\n" for c in cues))
(out / "cues.json").write_text(json.dumps(cues, indent=1))
report = "FIXES\n" + "\n".join(log or ["(none)"]) + "\n\nCHECK (retake or add a correction)\n" + "\n".join(check or ["(none)"]) + "\n"
(out / "caption-check.txt").write_text(report)
print(open(out / "captions.srt").read()); print(report)
