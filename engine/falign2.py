"""Drift-tolerant forced alignment of the owner's transcript to a raw clip (Whisper cross-attention).
The transcript's clock can drift from the video, also inside one clip (it skips silent stretches), so each
~20 s window of cues searches nearby offsets and keeps the one Whisper is most confident about; the offset
carries forward to the next window.
usage: falign2.py <raw.mp4> <compact.txt> <clip_real_start_s> <drift_s> <out.json> [head_s tail_s [planned_end_transcript_s]]
With head_s/tail_s only the first head_s and last tail_s seconds are aligned (hook captions + clean ending).
compact.txt lines: "MMM:SS text" in transcript time. drift = real - transcript at the clip start.
Writes [[start, end, word, cue_index, prob, window_confidence], ...] in raw-clip seconds."""
import os, sys, re, json, subprocess
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.tokenizer import Tokenizer
src, comp, cstart, drift, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
M = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=4)
tok = Tokenizer(M.hf_tokenizer, True, task="transcribe", language="bn")
pcm = subprocess.run(["ffmpeg","-v","error","-i",src,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
a = np.frombuffer(pcm, np.int16).astype(np.float32)/32768; dur = len(a)/16000
PUN = r"[।,?!\"'‘’“”—\-:;()]+"
clean = lambda x: re.sub(r"\s+", " ", re.sub(PUN, " ", x)).strip()
cues = []
for ln in open(comp, encoding="utf-8"):
    m = re.match(r"(\d+):(\d+) (.*)", ln.strip())
    if m:
        t = int(m[1])*60 + int(m[2]) + drift - cstart
        if -4 < t < dur + 12: cues.append([t, clean(m[3])])
ntok = [len(tok.encode(" " + c[1])) for c in cues]
HEAD, TAIL = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (1e9, 0)
# optional 8th arg: the planned end in transcript seconds; then the tail region is centred on it, not on the
# file's end (re-cuts carry extra padding, and the drift estimate can be off by a minute)
PE = float(sys.argv[8]) + drift - cstart if len(sys.argv) > 8 else None
groups, g, n, region = [], [], 0, []
for i in range(len(cues)):
    if PE is None:
        r = 0 if cues[i][0] < HEAD else (1 if cues[i][0] > dur - TAIL - 15 else None)
    else:
        r = 0 if cues[i][0] < HEAD else (1 if PE - 40 < cues[i][0] < PE + 25 else None)
    if r is None: continue
    if g and (n + ntok[i] > 360 or cues[i][0] - cues[g[0]][0] > 22 or r != region[-1]):
        groups.append(g); g, n = [], 0
    if not g: region.append(r)
    g.append(i); n += ntok[i]
if g: groups.append(g)
def run(g, w0, w1):
    w0, w1 = max(0.0, w0), min(dur, w1)
    if w1 - w0 < 1.5: return -1, []
    ch = a[int(w0*16000):int(w1*16000)]; f = M.feature_extractor(ch); nf = f.shape[-1]
    f = np.pad(f, ((0,0),(0,max(0,3000-nf))))[:, :3000]
    toks = tok.encode(" " + " ".join(cues[i][1] for i in g))[:400]
    al = M.find_alignment(tok, [toks], M.encode(f), min(nf, 3000))[0]
    p = np.array([w["probability"] for w in al]) if al else np.array([0.0])
    return float(np.median(p)), [(w["start"]+w0, w["end"]+w0, w["word"].strip(), w["probability"]) for w in al]
carry, res = 0.0, []
for gi, g in enumerate(groups):
    t0 = cues[g[0]][0]
    span = (cues[groups[gi+1][0]][0] if gi+1 < len(groups) else cues[g[-1]][0] + 7) - t0
    span = min(max(span, 3), 27)
    tried = {}
    first_tail = gi > 0 and region[gi] != region[gi-1]
    if first_tail: span = min(span, 22)
    def score(o):
        if o not in tried: tried[o] = run(g, t0 + carry + o - 1.0, t0 + carry + o + span + 1.0)
        return tried[o][0]
    lim = 32 if first_tail else 12
    for o in (0, -2.5, 2.5): score(o)
    best = max(tried, key=lambda o: tried[o][0])
    step = 3 if best > 0 else -3
    while best != 0 and abs(best + step) <= lim:      # climb while confidence improves
        o = best + step
        if score(o) <= tried[best][0] + 0.005: break
        best = o
    if first_tail and tried[best][0] < 0.75:           # drift jumps hide in silent stretches: probe further ahead
        for o in (6, 10, 15, 20, 26, 32, -6, -12):
            if score(o) > tried[best][0] + 0.03: best = o
        for o in (best - 2, best + 2):
            if score(o) > tried[best][0]: best = o
    if t0 + carry + best > dur - 1: continue
    carry += best
    if region[gi] == 1 and tried[best][0] < 0.6:     # tail text the clip doesn't reach (or can't place): drop it
        print(f"win {gi} t={t0:.1f} dropped p={tried[best][0]:.2f}", flush=True); continue
    counts = [len(cues[i][1].split()) for i in g]; bounds = np.cumsum(counts); k = 0
    for s, e, wd, p in tried[best][1]:
        if not wd: continue
        ci = g[min(int(np.searchsorted(bounds, k, side="right")), len(g)-1)]
        res.append([round(s, 2), round(e, 2), wd, ci, round(p, 2), round(tried[best][0], 2)]); k += 1
    print(f"win {gi} t={t0:.1f} off={best:+} carry={carry:+.1f} p={tried[best][0]:.2f}", flush=True)
json.dump(res, open(out, "w"), ensure_ascii=False)
