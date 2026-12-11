"""Deterministic render check: compare per-frame capture hashes and decoded-frame MD5s of two renders.
Usage: python det_check.py a.mp4 b.mp4  When <name>.capture-sha256.txt files sit beside both renders, their per-frame capture hashes are compared too."""
import sys, subprocess, os
def framemd5(p):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-map', '0:v', '-f', 'framemd5', '-'], capture_output=True, text=True, check=True).stdout
    return [l.split(',')[-1].strip() for l in out.splitlines() if l and not l.startswith('#')]
if '-h' in sys.argv[1:] or '--help' in sys.argv[1:] or len(sys.argv) != 3:
    print(__doc__.strip()); sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help') else 2)
a, b = sys.argv[1:3]
for p in (a, b):
    if not os.path.exists(p): sys.exit(f'not found: {p}')
fa, fb = framemd5(a), framemd5(b)
dec = [i for i, (x, y) in enumerate(zip(fa, fb)) if x != y]
print(f'decoded frames: {len(fa)} vs {len(fb)}; differing: {len(dec)} {dec[:10]}')
ca, cb = a[:-4] + '.capture-sha256.txt', b[:-4] + '.capture-sha256.txt'
if os.path.exists(ca) and os.path.exists(cb):
    ha, hb = open(ca).read().split('\n'), open(cb).read().split('\n')
    cap = [x.split()[0] for x, y in zip(ha, hb) if x != y]
    print(f'captured PNGs: {len([x for x in ha if x])} frames; differing: {len(cap)} {cap[:10]}')
ok = len(fa) == len(fb) and not dec
print('DETERMINISTIC' if ok else 'NOT DETERMINISTIC'); sys.exit(0 if ok else 1)
