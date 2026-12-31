"""Sound design for the one-chance promo. Usage: python3 sound.py <hook_clip.mp4> <out.wav> [voice.wav]"""
import subprocess, sys, wave
import numpy as np
SR, DUR = 48000, 12.0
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
c = np.frombuffer(raw, np.float32).astype(float); f = np.ones(len(c)); k = int(.8*SR); f[-k:] = np.linspace(1,0,k)**2; add(c*f, 0, 1.5)
# bed: 120 bpm, starts on the cut; drops out for the countdown, returns on the answer
roots = [41.2, 41.2, 49.0, 36.7]; T = 3.9
while T < 11.5:
    beat = round((T-3.4)/.5); r = roots[(beat//4) % 4]
    add(kick(), T, .5); add(noise(.05, 6000, 12000)*np.exp(-tt(.05)*70), T+.25, .13, .3)
    for o in (0, .25):
        q = tt(.24); add(np.tanh(2.2*np.sin(2*np.pi*r*2*q))*np.exp(-q*9)*np.minimum(1,q*200), T+o, .2)
    if beat % 2: add(noise(.14, 900, 6000)*np.exp(-tt(.14)*28), T, .2)
    T += .5
# title locks into its outline
add(boom(.8), 3.72, .6); add(boom(1.5), 3.9, .9)
for i, h in enumerate((330, 494, 659, 988)): add(bell(h, 1.4), 3.9, .11, (-.5, .5, -.2, .2)[i])
add(whoosh(.22), 4.2, .18)
# 14 classes, FREE stamp
add(whoosh(.35), 5.1, .55); add(boom(.8), 5.75, .7)
for i in range(14): add(tick(700*2**(i/12), .06), 5.8+i*.045, .22, (i % 7 - 3)*.15)
add(boom(1.0), 6.4, .8); add(bell(988), 6.4, .13)
# suggestion + marked book, FREE stamp
add(whoosh(.3), 7.1, .55); add(whoosh(.3), 7.4, .4)
for i in range(4): add(tick(1200+i*150), 7.6+i*.1, .16); add(noise(.12, 2500, 6000)*np.exp(-tt(.12)*15), 7.8+i*.1, .1, .3)
add(boom(1.0), 8.4, .8); add(bell(1319), 8.4, .12)
# search
add(whoosh(.35), 9.05, .55); add(tick(1300, .1), 9.6, .25)
for i in range(19): add(tick(2300+rng.integers(-200, 200), .03), 9.75+i*.75/19, .16)
add(whoosh(.45), 11.5, .5)
if len(sys.argv) > 3:   # voice: duck the bed under it
    raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[3],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    v = np.zeros(N); x = np.frombuffer(raw, np.float32)[:N]; v[:len(x)] = x
    e = np.convolve(np.abs(v), np.ones(7200)/7200, "same"); d = 1 - .6*np.clip(e/.03, 0, 1); L = L*d + v*1.6; R = R*d + v*1.6
S = np.tanh(np.stack([L, R], 1)*.8); S[-480:] *= np.linspace(1, 0, 480)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S*32000).astype("<i2").tobytes())
