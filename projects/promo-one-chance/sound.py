"""Sound design for the one-chance promo. Usage: python3 sound.py <hook_clip.mp4> <out.wav> [voice.wav]"""
import subprocess, sys, wave
import numpy as np
SR, DUR = 48000, 20.4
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
# hook: the clip's own audio carries the tension, and its impact tail rings over the cut
raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1],"-t","4.5","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
c = np.frombuffer(raw, np.float32).astype(float); f = np.ones(len(c)); k = int(.8*SR); f[-k:] = np.linspace(1,0,k)**2; add(c*f, 0, 1.5)
t = tt(3.4); add(np.sin(2*np.pi*(55*t + 14*t*t)) * (t/3.4)**2, 0, .16); add(whoosh(1.6), 1.8, .3)
for i in range(6): add(kick(.2), .4 + i*.5, .14 + i*.05)
# bed: 120 bpm, starts on the cut; drops out for the countdown, returns on the answer
roots = [41.2, 41.2, 49.0, 36.7]; T = 3.9
while T < 19.9:
    calm = 8.4 <= T < 11.4; beat = round((T-3.4)/.5); r = roots[(beat//4) % 4]
    if not calm: add(kick(), T, .5); add(noise(.05, 6000, 12000)*np.exp(-tt(.05)*70), T+.25, .13, .3)
    for o in (0, .25):
        q = tt(.24); add(np.tanh(2.2*np.sin(2*np.pi*r*2*q))*np.exp(-q*9)*np.minimum(1,q*200), T+o, .1 if calm else .2)
    if beat % 2 and not calm: add(noise(.14, 900, 6000)*np.exp(-tt(.14)*28), T, .2)
    T += .5
add(boom(), 3.43, .55)
add(whoosh(.35), 4.25, .4); add(whoosh(.5), 5.35, .5); add(boom(.7), 5.92, .6); add(boom(1.2), 6.42, .9)
add(whoosh(.4), 7.1, .55); add(boom(.5), 7.42, .4)
for i in range(4): add(tick(900+i*120), 7.8+i*.09, .16)
for i in range(3): add(tick(1500+i*250, .12), 8.4+i, .5); add(tick(1100, .06), 8.9+i, .22)
q = tt(3); add(np.sin(2*np.pi*(180*q+45*q*q))*(q/3)**2, 8.4, .07); add(whoosh(.7), 10.7, .5)
add(boom(1.0), 11.4, .85)
for i, h in enumerate((659, 830, 988, 1319)): add(bell(h), 11.5+i*.06, .15, (-.4, .4, -.2, .2)[i])
add(tick(500, .15), 12.05, .25); add(whoosh(.3), 12.0, .25); add(whoosh(.3), 13.12, .4)
for i in range(25): add(tick(600*2**(i/14), .06), 13.6+i*.042, .24, (i % 5 - 2)*.2)
add(boom(.6), 14.65, .5); add(whoosh(.55), 15.35, .7)
add(boom(1.0), 16.0, .7); add(boom(1.5), 16.16, .85)
for i, h in enumerate((330, 494, 659, 988)): add(bell(h, 1.6), 16.16, .1, (-.5, .5, -.2, .2)[i])
for a in (16.6, 17.0, 17.9): add(whoosh(.22), a-.1, .16)
add(tick(1300, .1), 17.45, .25)
for i in range(19): add(tick(2300+rng.integers(-200, 200), .03), 17.7+i*1.1/19, .16)
add(whoosh(.45), 19.9, .5)
if len(sys.argv) > 3:   # voice: duck the bed under it
    raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[3],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    v = np.zeros(N); x = np.frombuffer(raw, np.float32)[:N]; v[:len(x)] = x
    e = np.convolve(np.abs(v), np.ones(7200)/7200, "same"); d = 1 - .6*np.clip(e/.03, 0, 1); L = L*d + v*1.6; R = R*d + v*1.6
S = np.tanh(np.stack([L, R], 1)*.8); S[-480:] *= np.linspace(1, 0, 480)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S*32000).astype("<i2").tobytes())
