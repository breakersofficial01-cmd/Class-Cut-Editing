"""Force-align the owner's transcript text to a raw clip with Whisper cross-attention (no decoding).
usage: falign.py <raw.mp4> <compact.txt> <clip_real_start_s> <drift_s> <out.json> [model]
Writes [[start, end, word, cue_index], ...] in raw-clip seconds and prints a readable timeline."""
import os, sys, re, json, subprocess, time
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.tokenizer import Tokenizer
from faster_whisper.vad import get_speech_timestamps, VadOptions
src, comp, cstart, drift, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
M = WhisperModel(sys.argv[6] if len(sys.argv) > 6 else "large-v3", device="cpu", compute_type="int8", cpu_threads=4)
tok = Tokenizer(M.hf_tokenizer, True, task="transcribe", language="bn")
pcm = subprocess.run(["ffmpeg","-v","error","-i",src,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
a = np.frombuffer(pcm, np.int16).astype(np.float32)/32768; dur = len(a)/16000
runs = [(s["start"]/16000, s["end"]/16000) for s in get_speech_timestamps(a, VadOptions(min_silence_duration_ms=180, speech_pad_ms=30))]
on = np.array([r[0] for r in runs]) if runs else np.array([0.0])
cues = []
for ln in open(comp, encoding="utf-8"):
    m = re.match(r"(\d+):(\d+) (.*)", ln.strip())
    if m:
        t = int(m[1])*60 + int(m[2]) + drift - cstart
        if -2 < t < dur - 0.3:
            o = on[np.argmin(abs(on - t))]
            cues.append([float(o if abs(o - t) < 1.6 else max(0, t)), m[3]])
# group cues into <=26 s windows
clean = lambda x: re.sub(r"\s+", " ", re.sub(r"[।,?!\"'—\-:;]+", " ", x)).strip()
ntok = [len(tok.encode(" " + clean(c[1]))) for c in cues]
groups, g, n = [], [], 0
for i, c in enumerate(cues):
    if g and (n + ntok[i] > 380 or c[0] - cues[g[0]][0] > 24):
        groups.append(g); g, n = [], 0
    g.append(i); n += ntok[i]
if g: groups.append(g)
res = []
for gi, g in enumerate(groups):
    w0 = max(0.0, cues[g[0]][0] - 1.2)
    nxt = cues[groups[gi+1][0]][0] if gi + 1 < len(groups) else dur
    w1 = min(dur, nxt + 1.0, w0 + 30.0)
    chunk = a[int(w0*16000):int(w1*16000)]
    feats = M.feature_extractor(chunk)
    nf = feats.shape[-1]
    feats = np.pad(feats, ((0,0),(0,max(0,3000-nf))))[:, :3000]
    enc = M.encode(feats)
    text = " ".join(cues[i][1] for i in g)
    text = re.sub(r"[।,?!\"'—\-:;।]+", " ", text)
    toks = tok.encode(" " + re.sub(r"\s+", " ", text).strip())
    ali = M.find_alignment(tok, [toks], enc, min(nf, 3000))[0]
    # map words back to cue index by running word count
    counts = [len(re.sub(r"[।,?!\"'—\-:;]+"," ",cues[i][1]).split()) for i in g]
    bounds = np.cumsum(counts)
    k = 0
    for w in ali:
        wd = w["word"].strip()
        if not wd: continue
        ci = g[min(int(np.searchsorted(bounds, k, side="right")), len(g)-1)]
        res.append([round(w["start"]+w0, 2), round(w["end"]+w0, 2), wd, ci]); k += 1
json.dump(res, open(out, "w"), ensure_ascii=False)
line = ""
for s, e, wd, ci in res: line += f"[{s:.1f}]{wd} "
print(line)
