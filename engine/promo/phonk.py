"""Original drift-phonk beat (synthesized, royalty-free). 150 BPM, F# minor, one bar = 1.6 s.
phonk(beats) -> stereo float array [n, 2] at 48 kHz; the drop is sample 0."""
import numpy as np
SR, BPM = 48000, 150
BEAT = 60 / BPM; STEP = BEAT / 4
tt = lambda d: np.arange(int(round(SR * d))) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(11)

def band(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(F / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 4), len(x))
def square(f, t):   # band-limited, no aliasing
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 40, 2) if f * k < 13000)
def cowbell(m, d=.34):   # 808 cowbell: two detuned squares, driven
    t = tt(d); f = hz(m); x = square(f, t) + .55 * square(f * 1.4826, t)
    env = .65 * np.exp(-t * 34) + .5 * np.exp(-t * 8.5)
    return np.tanh(2.6 * band(x, 480, 5200) * env) * np.minimum(1, t * 2500) * np.minimum(1, (d - t) * 200)
def kick():
    t = tt(.3); ph = 2 * np.pi * (50 * t + 5.2 * (1 - np.exp(-t * 42)))
    return np.tanh(3.2 * np.sin(ph) * np.exp(-t * 9)) + .5 * rng.standard_normal(len(t)) * np.exp(-t * 420)
def clap():
    t = tt(.24); e = sum(np.where(t >= o, np.exp(-(t - o) * r), 0) for o, r in ((0, 180), (.011, 180), (.022, 22)))
    return np.tanh(1.8 * band(rng.standard_normal(len(t)), 900, 7000) * e)
def hat(o=False):
    t = tt(.17 if o else .045); return band(rng.standard_normal(len(t)), 7500, 15000) * np.exp(-t * (16 if o else 85))
def bass(m, d, slide=0):   # distorted 808; upper harmonics keep it audible on phone speakers
    t = tt(d); f = hz(m) * 2 ** (slide / 12 * np.clip((t / d - .55) / .3, 0, 1))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    return (np.tanh(5 * x) * .7 + .3 * np.tanh(14 * x + .5)) * np.minimum(1, t * 400) * np.minimum(1, (d - t) * 90)

LEAD = [[(0, 78), (3, 78), (6, 81), (8, 78), (10, 76), (12, 73), (14, 76)],
        [(0, 78), (3, 78), (6, 83), (8, 81), (10, 78), (12, 85), (14, 83)],
        [(0, 78), (2, 78), (3, 81), (6, 78), (8, 76), (10, 73), (12, 76), (13, 78), (14, 81)],
        [(0, 86), (3, 85), (6, 81), (8, 83), (10, 81), (12, 78), (14, 76), (15, 77)]]
ROOT = [30, 30, 26, 28]; BASS = [(0, 3, 0), (3, 3, 0), (6, 4, 0), (10, 2, 0), (12, 4, 5)]
KICKS = [0, 4, 8, 12]   # steps in a bar; [0, 3, 6, 10, 12] gives a Brazilian-funk bounce

def phonk(beats):
    n = int(round(SR * BEAT * beats)); tail = n + SR
    B = {k: np.zeros(tail) for k in ("lead", "bass", "kick", "clap", "hat")}
    def put(k, x, s, g=1.):
        i = int(round(s * STEP * SR)); m = min(len(x), n - i)
        if m > 0: B[k][i:i+m] += x[:m] * g
    for bar in range(int(np.ceil(beats / 4))):
        z = bar * 16; j = bar % 4
        for s, m in LEAD[j]: put("lead", cowbell(m), z + s); put("lead", cowbell(m - 12), z + s, .5)
        for s, l, sl in BASS: put("bass", bass(ROOT[j] + (12 if ROOT[j] < 28 else 0), l * STEP * .97, sl), z + s)
        for q in range(max(4, len(KICKS))):
            if q < len(KICKS): put("kick", kick(), z + KICKS[q])
            if q < 4: put("hat", hat(True), z + q * 4 + 2, .9)
        if j % 2: put("kick", kick(), z + 14, .8); put("clap", clap(), z + 15, .5)
        for q in (4, 12): put("clap", clap(), z + q)
        for s in range(16): put("hat", hat(), z + s, .75 if s % 2 else .45)
    pump = np.ones(tail)
    for q in range(int(np.ceil(beats))):   # sidechain: everything ducks under the kick
        i = int(round(q * BEAT * SR)); d = 1 - .75 * np.exp(-tt(BEAT) * 13); m = min(len(d), tail - i); pump[i:i+m] = d[:m]
    lead = B["lead"] * (.5 + .5 * pump)
    def room(x, seed):
        r = np.random.default_rng(seed); t = tt(.55); ir = band(r.standard_normal(len(t)), 500, 5000) * np.exp(-t * 9); ir /= np.sqrt((ir ** 2).sum())
        m = len(x) + len(ir); return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
    e = int(3 * STEP * SR); echo = np.concatenate([np.zeros(e), lead[:-e]])
    out = []
    for ch in (0, 1):
        wet = .16 * room(lead, 20 + ch) + .2 * room(B["clap"], 30 + ch)
        w = .74 * lead + (.27 if ch else .13) * echo + wet + .27 * B["bass"] * pump + .7 * B["kick"] + .6 * B["clap"] + (.36 if ch else .28) * B["hat"]
        out.append(np.tanh(1.25 * w))
    y = np.stack([band(o, 38, 18000) for o in out], 1)[:n]
    return y / np.abs(y).max()
