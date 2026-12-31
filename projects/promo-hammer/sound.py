"""Sound design for the hammer promo. Usage: python3 sound.py <hook_clip.mp4> <out.wav> [voice.wav]"""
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
# hook: only the clip's own audio, cut like the picture (hits sound ~0.1 s before they show, so part 2 starts earlier)
def clip(a, d): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(d),"-i",sys.argv[1],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout, np.float32).astype(float)
x = clip(0, 70/30); x[-480:] *= np.linspace(1, 0, 480); add(x, 0, 1.05)
x = clip(23.40, 1.3); x[-9600:] *= np.linspace(1, 0, 9600); add(x, 70/30, 1.05)
# music: Brazilian-funk bounce with its own riff, dropping on the last hammer blow (3.4 s); b(n) = time of beat n
b = lambda n: 3.4 + n*BEAT
phonk.KICKS = [0, 3, 6, 10, 12]
phonk.LEAD = [[(0, 76), (3, 76), (6, 79), (10, 76), (12, 74), (14, 71)], [(0, 76), (3, 76), (6, 79), (10, 81), (12, 79), (14, 83)],
              [(0, 88), (3, 86), (6, 83), (10, 79), (12, 81), (14, 79)], [(0, 76), (2, 76), (3, 79), (6, 83), (10, 81), (12, 79), (13, 78), (14, 74)]]
phonk.ROOT = [28, 28, 36, 35]; phonk.BASS = [(0, 3, 0), (3, 3, 0), (6, 4, 0), (10, 2, 0), (12, 4, -5)]
m = phonk.phonk(21); i = round(3.4*SR); L[i:i+len(m)] += m[:, 0]*.62; R[i:i+len(m)] += m[:, 1]*.62
def clang(d=.5): t = tt(d); return (sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*g for f, k, g in ((1130, 9, 1), (1797, 12, .8), (2743, 16, .7), (4120, 24, .5))) + 1.2*noise(d, 1500, 9000)*np.exp(-t*90))/2.4
# anvil answers the kick, quietly, all through the track
for n in range(21):
    if n % 4 == 1: add(clang(.25), b(n)+BEAT/2, .1, .3)
    if n % 4 == 3: add(clang(.25), b(n)+BEAT/4*3, .08, -.3)
# every hammer blow in the picture
for n in (0, 1, 6, 8, 13, 16): add(boom(1.0), b(n), .42); add(clang(), b(n), .34); add(whoosh(.2), b(n)-.2, .18 if n else 0)
for k in range(14): add(tick(740*2**(k/12), .06), 5.95+k*.045, .12, (k % 7 - 3)*.15)
add(whoosh(.3), 7.15, .3); add(whoosh(.3), 9.15, .3)
for k in range(19): add(tick(2300+rng.integers(-200, 200), .03), 9.95+k*.7/19, .1)
add(whoosh(.4), b(21)-.4, .4)
if len(sys.argv) > 3:   # voice: duck the bed under it
    raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[3],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    v = np.zeros(N); x = np.frombuffer(raw, np.float32)[:N]; v[:len(x)] = x
    e = np.convolve(np.abs(v), np.ones(7200)/7200, "same"); d = 1 - .6*np.clip(e/.03, 0, 1); L = L*d + v*1.6; R = R*d + v*1.6
S = np.tanh(np.stack([L, R], 1)*.95); S[-480:] *= np.linspace(1, 0, 480)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S*32000).astype("<i2").tobytes())
