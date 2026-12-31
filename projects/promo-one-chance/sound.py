"""Sound design for the one-chance promo. Usage: python3 sound.py <hook_clip.mp4> <out.wav> [voice.wav]"""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../engine/promo"))
from phonk import BEAT, phonk  # noqa: E402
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
# hook: only the clip's own audio, so it reads as a raw post (nothing added before 3.4 s), and its impact tail rings over the cut
raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1],"-t","4.5","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
c = np.frombuffer(raw, np.float32).astype(float); f = np.ones(len(c)); k = int(.8*SR); f[-k:] = np.linspace(1,0,k)**2; add(c*f, 0, 2.0)
# music: phonk drops on the car's impact (3.4 s) and plays 21 beats, up to the loop; b(n) = time of beat n
b = lambda n: 3.4 + n*BEAT
m = phonk(21); i = round(3.4*SR); L[i:i+len(m)] += m[:, 0]*.62; R[i:i+len(m)] += m[:, 1]*.62
# effects sit under the music, on the same beats as the picture
add(boom(1.0), b(0), .35); add(boom(1.0), b(1), .4)                      # MCQ BOOSTER locks
add(whoosh(.35), b(6)-.35, .3); add(boom(.8), b(6), .3)                  # 14 locks
for k in range(14): add(tick(740*2**(k/12), .06), 5.85+k*.055, .12, (k % 7 - 3)*.15)
add(boom(1.0), b(8), .45); add(bell(1480), b(8), .1)                     # FREE
add(whoosh(.3), 7.15, .35)
add(boom(1.0), b(12), .45); add(bell(1480), b(12), .1)                   # FREE again
add(whoosh(.35), 9.1, .35)
for k in range(19): add(tick(2300+rng.integers(-200, 200), .03), 9.9+k*.7/19, .1)
add(whoosh(.4), b(21)-.4, .4)
if len(sys.argv) > 3:   # voice: duck the bed under it
    raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[3],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    v = np.zeros(N); x = np.frombuffer(raw, np.float32)[:N]; v[:len(x)] = x
    e = np.convolve(np.abs(v), np.ones(7200)/7200, "same"); d = 1 - .6*np.clip(e/.03, 0, 1); L = L*d + v*1.6; R = R*d + v*1.6
S = np.tanh(np.stack([L, R], 1)*.95); S[-480:] *= np.linspace(1, 0, 480)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S*32000).astype("<i2").tobytes())
