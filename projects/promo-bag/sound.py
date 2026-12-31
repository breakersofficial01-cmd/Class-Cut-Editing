"""Sound design for the school-bag promo. Usage: python3 sound.py <hook_clip.mp4> <out.wav> [voice.wav]"""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../engine/promo"))
import phonk  # noqa: E402
BEAT = phonk.BEAT
SR, DUR = 48000, 12.2
N = int(SR * DUR); L = np.zeros(N); R = np.zeros(N); rng = np.random.default_rng(3)
tt = lambda d: np.arange(int(SR * d)) / SR
def add(x, t, g=1.0, pan=0.0):
    i = int(t * SR); n = min(len(x), N - i)
    if n > 0:
        L[i:i+n] += x[:n] * g * min(1, 1 - pan); R[i:i+n] += x[:n] * g * min(1, 1 + pan)
def band(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(F * np.exp(-np.maximum(0, lo - f) / (lo * .3)) * np.exp(-np.maximum(0, f - hi) / (hi * .3)), len(x))
def noise(d, lo, hi): x = band(rng.standard_normal(int(SR * d)), lo, hi); return x / np.abs(x).max()
def kick(d=.32): t = tt(d); return np.sin(2*np.pi*(48*t + 9*(1-np.exp(-t*30)))) * np.exp(-t*11)
def boom(d=1.1): t = tt(d); return np.tanh(1.8*np.sin(2*np.pi*(38*t + 7*(1-np.exp(-t*14)))) * np.exp(-t*3.6)) + .35*noise(d, 80, 1400)*np.exp(-t*16)
def whoosh(d, up=True):
    t = tt(d)/d; a = noise(d, 300, 1500); b = noise(d, 1800, 7000); e = t**2.4 if up else (1-t)**2
    return (a*(1-t if up else t) + b*(t if up else 1-t)) * e
def tick(f=1800, d=.07): t = tt(d); return (np.sin(2*np.pi*f*t) + .4*np.sin(2*np.pi*f*2.4*t)) * np.exp(-t*70)
def bell(f, d=.9): t = tt(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(4+3*k))/k for k in (1, 2, 3.01))
# hook: only the clip's own audio, cut like the picture (bag thud, then the push-in on the late boy)
def clip(a, d): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(d),"-i",sys.argv[1],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout, np.float32).astype(float)
x = clip(0, 63/30); x[-960:] *= np.linspace(1, 0, 960); add(x, 0, 2.4)
x = clip(7.0, 1.3); x[:480] *= np.linspace(0, 1, 480); x[-960:] *= np.linspace(1, 0, 960); add(x, 63/30, 2.4)
# music: Brazilian-funk bounce with its own riff, dropping on the drawn bag's landing (3.4 s); b(n) = time of beat n
b = lambda n: 3.4 + n*BEAT
phonk.KICKS = [0, 3, 6, 8, 11, 14]
phonk.LEAD = [[(0, 74), (2, 74), (4, 77), (6, 74), (8, 81), (11, 79), (14, 77)], [(0, 74), (2, 74), (4, 77), (6, 74), (8, 72), (11, 69), (14, 72)],
              [(0, 82), (2, 81), (4, 79), (6, 77), (8, 79), (11, 77), (14, 74)], [(0, 81), (3, 81), (6, 81), (8, 86), (11, 84), (13, 81), (14, 79), (15, 77)]]
phonk.ROOT = [26, 26, 34, 33]; phonk.BASS = [(0, 3, 0), (3, 3, 0), (6, 2, 0), (8, 3, 0), (11, 3, 0), (14, 2, 5)]
m = phonk.phonk(21); i = round(3.4*SR); L[i:i+len(m)] += m[:, 0]*.62; R[i:i+len(m)] += m[:, 1]*.62
def school_bell(d):   # electric bell: a clapper hitting a gong about 22 times a second
    n = int(d*SR); y = np.zeros(n + SR); t = tt(.5); g = sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*a for f, k, a in ((1480, 7, 1), (2210, 9, .7), (3570, 14, .6), (5230, 22, .4)))
    for i in range(int(d*22)): j = int(i/22*SR); y[j:j+len(g)] += g*(.8+.2*(i % 2))
    return y[:n + SR//3]*np.concatenate([np.ones(n), np.linspace(1, 0, SR//3)**2])/4
def thud(d=.4): t = tt(d); return np.tanh(2.2*np.sin(2*np.pi*(70*t + 4*(1-np.exp(-t*30))))*np.exp(-t*12)) + .7*noise(d, 150, 2200)*np.exp(-t*34)
def pop(up=1): t = tt(.12); return np.sin(2*np.pi*(320*t + up*2600*t**2))*np.exp(-t*22)
add(thud(), b(0), .8); add(boom(1.0), b(0), .4); add(school_bell(.75), b(0), .3)
for a, g in ((b(1)-.2, .35), (b(1), .5), (b(6), .45), (b(8), .5), (b(10), .3), (b(10.5), .3), (b(13), .5), (b(16), .4)):   # thrown out of the bag, landing on the beat
    if a-.26 >= b(0): add(whoosh(.22), a-.24, .16); add(pop(), a-.26, .2)   # nothing of ours over the hook
    add(thud(), a, g)
add(school_bell(.3), b(8), .14); add(school_bell(.3), b(13), .14)
for k in range(14): add(tick(740*2**(k/12), .06), 6.08+k*.04, .12, (k % 7 - 3)*.15)
add(whoosh(.3), 7.15, .3); add(whoosh(.3), 9.15, .3)
for k in range(19): add(tick(2300+rng.integers(-200, 200), .03), 9.95+k*.7/19, .1)
add(whoosh(.5), 11.4, .45)
if len(sys.argv) > 3:   # voice: duck the bed under it
    raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[3],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    v = np.zeros(N); x = np.frombuffer(raw, np.float32)[:N]; v[:len(x)] = x
    e = np.convolve(np.abs(v), np.ones(7200)/7200, "same"); d = 1 - .6*np.clip(e/.03, 0, 1); L = L*d + v*1.6; R = R*d + v*1.6
S = np.tanh(np.stack([L, R], 1)*.95); S[-480:] *= np.linspace(1, 0, 480)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S*32000).astype("<i2").tobytes())
