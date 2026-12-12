"""YouTube intro edit (16:9) in the "lavender kinetic" style (owner-approved default since 2026-12-12).

Decoded from reference 02 (docs/references/ref02-lavender-kinetic.md):
  TEXT  flat 2D, heavy bold italic. Big keyword = vertical lavender->pink gradient, small lines white,
        soft drop shadow only (no 3D, no outline, no glow). Three-tier stack in the empty space beside
        the teacher: lead line on top, BIG keyword, tail line right-aligned to the big word's end.
        Lines enter one after another (~0.25 s apart) with typewriter-spread, blur-in or slide-left.
        Final "summary" line sits bottom-center, keywords in gradient ([g]..[/g]).
  PICTURE mostly static; optional first-frame punch-in and optional zooms; one warm light leak
        (red-orange -> white flash -> red burn) at the idea change.
  SOUND  opening sparkle, whoosh on slide-ins, soft ticks on typewriter, air on blur-ins, whoosh+sparkle
        on leaks.
Keeps source resolution, fps, length, speed and speech level (only a peak limiter).

Usage: python3 kinetic_intro.py <config.json> <source.mp4> <out.mp4>
Set KINETIC_PREVIEW=1 to allow fallback fonts for a test render (never deliver such a render).
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(HERE, "fonts")
PRESET = os.path.join(HERE, "style", "presets", "lavender_kinetic.json")

SRC, OUT = sys.argv[2], sys.argv[3]
cfg = json.load(open(PRESET))
_proj = json.load(open(sys.argv[1]))
CAP = {**cfg["caption_style"], **_proj.get("caption_style", {})}
cfg.update(_proj)
cfg["caption_style"] = CAP
W, H = 1280, 720                     # design space; real frame size is probed


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate,sample_rate", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"]
    v = next(x for x in st if x["codec_type"] == "video")
    a = next((x for x in st if x["codec_type"] == "audio"), {"sample_rate": "44100"})
    num, den = map(int, v["r_frame_rate"].split("/"))
    fps = num / den
    return int(v["width"]), int(v["height"]), (int(fps) if fps == int(fps) else round(fps, 3)), int(a["sample_rate"])


FW, FH, FPS, SR = _probe(SRC)
K = FW / W                           # design -> frame scale (16:9 assumed)


# ---------- fonts ----------
def _font_path(name):
    p = os.path.join(FONTS_DIR, name)
    if os.path.exists(p):
        return p
    fb = CAP.get("fallback_fonts", {}).get(name)
    if fb and os.environ.get("KINETIC_PREVIEW") == "1":
        print(f"WARNING: {name} missing, PREVIEW ONLY with {fb}", file=sys.stderr)
        return os.path.join(FONTS_DIR, fb)
    sys.exit(f"missing font engine/fonts/{name} (run engine/setup.sh; Li Ador must be uploaded by the owner)")


BN_FONT = _font_path(CAP["fonts"]["bangla"])
LA_FONT = _font_path(CAP["fonts"]["latin"])
_fc = {}


def font(kind, size):
    key = (kind, size)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(BN_FONT if kind == "bn" else LA_FONT, size,
                                      layout_engine=ImageFont.Layout.RAQM)
    return _fc[key]


def runs(text):
    """Split into (chunk, script) runs; ASCII letters/digits -> latin font, the rest -> Bangla."""
    out = []
    for ch in text:
        k = "la" if (ch.isascii() and ch.isalnum()) else ("bn" if not ch.isascii() else None)
        if k is None:                      # space / punctuation joins the current run
            k = out[-1][1] if out else "bn"
        if out and out[-1][1] == k:
            out[-1][0] += ch
        else:
            out.append([ch, k])
    return [tuple(r) for r in out]


def clusters(text):
    """Grapheme-ish clusters for Bangla (consonant + hasanta joins, vowel signs/marks attach)."""
    out = []
    for ch in text:
        join = out and (unicodedata.category(ch).startswith("M") or ch in "‌‍"
                        or out[-1].endswith("্"))
        if join:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def parse_marks(text, default):
    """'[g]a[/g] b' -> [('a','grad'),(' b',default)]"""
    out, cur = [], default
    for part in re.split(r"(\[g\]|\[/g\])", text):
        if part == "[g]":
            cur = "grad"
        elif part == "[/g]":
            cur = default
        elif part:
            out.append((part, cur))
    return out


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


GT, GB = _hex(CAP["big_fill"]["top"]), _hex(CAP["big_fill"]["bottom"])
PAD = 40


def render_line(text, size, default_fill, backdrop=0.0):
    """RGBA image of one line at frame scale, cluster x-boundaries (for typewriter), ink box."""
    s = int(round(size * K))
    pieces = []                                   # (text, fill, script)
    for chunk, fill in parse_marks(text, default_fill):
        for r, sc in runs(chunk):
            pieces.append((r, fill, sc))
    asc = max(font(sc, s).getmetrics()[0] for _, _, sc in pieces)
    desc = max(font(sc, s).getmetrics()[1] for _, _, sc in pieces)
    lang = {"bn": "bn", "la": "en"}
    widths = [font(sc, s).getlength(t, language=lang[sc]) for t, _, sc in pieces]
    w = int(sum(widths)) + 2 * PAD
    h = asc + desc + 2 * PAD
    mask_white = Image.new("L", (w, h), 0)
    mask_grad = Image.new("L", (w, h), 0)
    x = PAD
    bounds = [PAD]
    for (t, fill, sc), wd in zip(pieces, widths):
        f = font(sc, s)
        m = mask_grad if fill == "grad" else mask_white
        ImageDraw.Draw(m).text((x, PAD + asc), t, font=f, anchor="ls", fill=255, language=lang[sc])
        acc = ""
        for cl in clusters(t):
            acc += cl
            if not cl.isspace():
                bounds.append(x + f.getlength(acc, language=lang[sc]))
        x += wd
    ink = np.maximum(np.asarray(mask_grad), np.asarray(mask_white))
    rows = np.where(ink.any(1))[0]
    cols = np.where(ink.any(0))[0]
    box = (int(cols[0]), int(rows[0]), int(cols[-1]), int(rows[-1]))
    # gradient spans the visible glyph band (top of ink -> bottom of ink)
    tt = np.clip((np.arange(h)[:, None] - box[1]) / max(box[3] - box[1], 1), 0, 1)
    grad = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        grad[..., i] = GT[i] + (GB[i] - GT[i]) * tt
    rgb = np.where(np.asarray(mask_grad)[..., None] > 0, grad, 255.0)
    face = Image.fromarray(np.dstack([rgb, ink]).astype(np.uint8), "RGBA")
    sh = CAP["shadow"]
    a = Image.fromarray(ink).filter(ImageFilter.GaussianBlur(sh["blur"] * K))
    a = a.point(lambda v: int(v * sh["opacity"]))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow.putalpha(a)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if backdrop > 0:          # soft dark halo so text reads over busy slides
        halo = Image.fromarray(ink).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14 * K))
        halo = halo.point(lambda v: min(255, int(v * 2.2 * backdrop)))
        hl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        hl.putalpha(halo)
        img.alpha_composite(hl)
    img.alpha_composite(shadow, (int(sh["offset"][0] * K), int(sh["offset"][1] * K)))
    img.alpha_composite(face)
    return img, sorted(set(int(b) for b in bounds)), box


# ---------- layout ----------
SIZES = {"lead": CAP["small_size"], "tail": CAP["small_size"], "big": CAP["big_size"],
         "summary": CAP["summary_size"]}
FILLS = {"lead": "white", "tail": "white", "big": "grad", "summary": "white"}
items = []
ov = CAP["line_overlap"]

for g in cfg["groups"]:
    pos = g.get("pos", "left")
    gx = g.get("x", CAP["x"])
    R = []
    for ln in g["lines"]:
        role = ln["role"]
        size = ln.get("size", SIZES[role])
        bd = g.get("backdrop", CAP.get("backdrop", 0.0))
        img, bnds, box = render_line(ln["text"], size, FILLS[role], bd)
        max_w = g.get("max_w")
        if max_w and (box[2] - box[0]) / K > max_w:      # auto-shrink to fit the free space
            size = size * max_w / ((box[2] - box[0]) / K)
            img, bnds, box = render_line(ln["text"], size, FILLS[role], bd)
        R.append(dict(ln=ln, role=role, img=img, bounds=bnds, box=box,
                      h=(box[3] - box[1]) / K, w=(box[2] - box[0]) / K))
    big = next((r for r in R if r["role"] == "big"), R[0])
    gaps = [ov * min(R[i]["h"], R[i + 1]["h"]) for i in range(len(R) - 1)]
    if pos == "bottom":            # stack ends at summary_y
        top = g.get("y", CAP["summary_y"]) - (sum(r["h"] for r in R) - sum(gaps))
    else:                          # big word's ink top sits at big_y
        bi = R.index(big)
        top = g.get("y", CAP["big_y"]) - sum(r["h"] for r in R[:bi]) + sum(gaps[:bi])
    y = top
    for i, r in enumerate(R):
        ln = r["ln"]
        if pos == "bottom":
            x_ink = gx if "x" in g else W / 2 - r["w"] / 2
        elif r["role"] == "tail" and r is not big:
            x_ink = gx + big["w"] - r["w"] + ln.get("dx", 0)
        else:
            x_ink = gx + ln.get("dx", 0)
        items.append(dict(img=r["img"], bounds=r["bounds"], box=r["box"],
                          x=x_ink * K - r["box"][0], y=y * K - r["box"][1],
                          at=ln["at"], end=ln.get("end", g["end"]),
                          anim=ln.get("in", CAP["entrances"].get(r["role"], "blur_in")),
                          exit=g.get("exit", CAP.get("exit", "cut"))))
        y += r["h"] - (gaps[i] if i < len(gaps) else 0)


def ease_out(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


ENT, EXIT = CAP["entrance_sec"], CAP["exit_sec"]


def fade(img, a):
    img = img.copy()
    img.putalpha(img.getchannel("A").point(lambda v: int(v * max(0.0, min(a, 1.0)))))
    return img


def draw_item(frame, it, ts):
    k = ts - it["at"]
    if k < 0 or ts >= it["end"] + (EXIT if it["exit"] == "blur_out" else 0):
        return
    img, x, y = it["img"], it["x"], it["y"]
    alpha_mul, blur = 1.0, 0.0
    if ts >= it["end"]:                                  # blur-out exit
        q = (ts - it["end"]) / EXIT
        alpha_mul, blur = 1 - q, 10 * q
    p = k / ENT
    if p < 1 and it["anim"] == "blur_in":
        e = ease_out(p)
        blur = max(blur, 14 * (1 - e))
        alpha_mul *= min(1.0, 0.15 + 1.2 * e)
    elif p < 1 and it["anim"] == "slide_left":
        e = ease_out(p)
        x = it["x"] - (it["x"] + it["box"][2] + 20) * (1 - e)
        streak = int(70 * K * (1 - e))
        if streak > 2:                                   # horizontal motion blur
            arr = np.asarray(img).astype(np.float32)
            acc = np.zeros_like(arr)
            for jj in range(6):
                acc += np.roll(arr, -int(streak * jj / 6), axis=1)
            img = Image.fromarray((acc / 6).astype(np.uint8), "RGBA")
    elif it["anim"] == "typewriter" and k < ENT * 1.4:
        b = it["bounds"]
        n = len(b) - 1
        e = ease_out(k / (ENT * 1.4))
        spread = CAP["type_spread"] * (b[-1] - b[0]) / max(n, 1) * (1 - e)
        canvas = Image.new("RGBA", (img.width + int(spread * n) + 10, img.height), (0, 0, 0, 0))
        for i in range(n):
            ti = i / max(n, 1) * ENT * 0.8
            if k < ti:
                break
            x0 = 0 if i == 0 else b[i]
            x1 = img.width if i == n - 1 else b[i + 1]
            sl = img.crop((x0, 0, x1, img.height))
            a = (k - ti) / 0.06
            canvas.alpha_composite(fade(sl, a) if a < 1 else sl, (int(x0 + spread * i), 0))
        img = canvas
    if blur > 0.3:
        img = img.filter(ImageFilter.GaussianBlur(blur * K))
    if alpha_mul < 1:
        img = fade(img, alpha_mul)
    frame.alpha_composite(img, (int(x), int(y)))


# ---------- picture ----------
def smooth(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


ZOOMS = list(cfg.get("zooms", []))
if cfg.get("first_frame_punch"):
    z, sec, cx, cy = cfg["first_frame_punch"]
    ZOOMS.insert(0, [0.0, sec, z, z, cx, cy])


def zoom_for(ts):
    for s, e, z0, z1, cx, cy in ZOOMS:
        if s <= ts < e:
            return z0 + (z1 - z0) * smooth((ts - s) / (e - s)), cx, cy
    return 1.0, W / 2, H / 2


def crop_zoom(fr, z, cx, cy):
    if abs(z - 1) < 1e-3:
        return Image.fromarray(fr)
    cw, ch = FW / z, FH / z
    x0 = min(max(cx * K - cw / 2, 0), FW - cw)
    y0 = min(max(cy * K - ch / 2, 0), FH - ch)
    return Image.fromarray(fr).resize((FW, FH), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


LEAK = cfg["leak"]
YY, XX = np.mgrid[0:FH // 8, 0:FW // 8].astype(np.float32) * 8 / K
_LC = [np.array(_hex(c), np.float32) / 255 for c in LEAK["palette"]]


def leak_layer(p):
    """Warm burn: orange wash -> white flash at ~40 % -> red film burn sweeping right, fading."""
    if p < 0.4:
        col = _LC[0] + (_LC[1] - _LC[0]) * smooth(p / 0.4)
        amp = np.sin(np.pi / 2 * p / 0.4)
    else:
        col = _LC[1] + (_LC[2] - _LC[1]) * smooth((p - 0.4) / 0.2)
        amp = 1 - smooth((p - 0.4) / 0.6)
    xb = -0.2 * W + 1.5 * W * p
    blob = np.exp(-(((XX - xb) / (0.45 * W)) ** 2 + ((YY - 0.5 * H) / (0.9 * H)) ** 2))
    # wash keeps the picture visible; only the moving blob burns to full white at the flash peak
    a = np.clip((0.45 + 0.75 * blob) * amp, 0, 1)
    small = np.clip(a[..., None] * col, 0, 1)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((FW, FH), Image.BILINEAR),
                      np.float32) / 255


def apply_leaks(arr, ts):
    for t0 in cfg.get("leaks", []):
        p = (ts - t0) / LEAK["sec"]
        if 0 <= p <= 1:
            f = arr.astype(np.float32) / 255
            arr = ((1 - (1 - f) * (1 - leak_layer(p))) * 255).astype(np.uint8)
    return arr


dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-r", str(FPS), "-"], stdout=subprocess.PIPE)
tmp_v = OUT + ".v.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{FW}x{FH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14",
                        "-preset", "medium", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
n, j = FW * FH * 3, 0
while True:
    b = dec.stdout.read(n)
    if len(b) < n:
        break
    ts = j / FPS
    fr = np.frombuffer(b, np.uint8).reshape(FH, FW, 3)
    im = crop_zoom(fr, *zoom_for(ts)).convert("RGBA")
    for it in items:
        draw_item(im, it, ts)
    out = apply_leaks(np.asarray(im.convert("RGB")), ts)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
    j += 1
enc.stdin.close()
enc.wait()
dur = j / FPS

# ---------- SFX ----------
rng = np.random.default_rng(7)


def env(m, attack, decay):
    t = np.arange(m) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def band_noise(m, lo, hi):
    spec = np.fft.rfft(rng.standard_normal(m))
    f = np.fft.rfftfreq(m, 1 / SR)
    spec *= ((f > lo) & (f < hi)) * 1.0
    s = np.fft.irfft(spec, m)
    return s / (np.abs(s).max() + 1e-9)


def sweep_noise(d, f0, f1, q=0.35):
    m = int(SR * d)
    out = np.zeros(m)
    blk = int(SR * 0.02)
    src = rng.standard_normal(m + blk)
    for i in range(0, m, blk):
        fc = f0 * (f1 / f0) ** (i / m)
        seg = src[i:i + 2 * blk]
        sp = np.fft.rfft(seg * np.hanning(len(seg)))
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        sp *= np.exp(-((np.log(fr + 1) - np.log(fc)) / q) ** 2)
        y = np.fft.irfft(sp, len(seg))
        out[i:i + len(y)] += y[:max(0, m - i)]
    return out / (np.abs(out).max() + 1e-9)


def whoosh():
    m = int(SR * 0.28)
    return 0.45 * sweep_noise(0.28, 700, 5000) * np.sin(np.linspace(0, np.pi, m)) ** 1.4


def tick():
    m = int(SR * 0.03)
    return 0.18 * band_noise(m, 3000, 9000) * env(m, 0.0005, 0.006)


def airy():
    m = int(SR * 0.25)
    return 0.22 * sweep_noise(0.25, 3000, 8000) * np.sin(np.linspace(0, np.pi, m)) ** 2


def sparkle():                       # rising shimmer, like the reference's opening
    hit_m = int(SR * 0.35)
    t = np.arange(hit_m) / SR
    out = np.zeros(int(SR * 1.0))
    for k, f in enumerate([2093, 2349, 2637, 3136, 3520, 4186, 4699]):
        tone = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in [(1, 1), (2.76, 0.4), (5.4, 0.25)])
        tone *= env(hit_m, 0.001, 0.08)
        shimmer = band_noise(hit_m, 8000, 15000) * env(hit_m, 0.001, 0.03) * 0.3
        i = int(SR * 0.085 * k)
        out[i:i + hit_m] += 0.22 * (tone + shimmer)
    return out


KIT = {"whoosh": whoosh, "tick": tick, "airy": airy, "sparkle": sparkle}
hits = [list(h) for h in cfg.get("sfx", [])]
for t0 in cfg.get("leaks", []):
    hits += [["whoosh", t0 - 0.1, 0.8], ["sparkle", t0, 0.6]]
for it in items:
    if it["anim"] == "slide_left":
        hits.append(["whoosh", it["at"] - 0.05, 0.6])
    elif it["anim"] == "typewriter":
        nb = len(it["bounds"]) - 1
        hits += [["tick", it["at"] + i / max(nb, 1) * ENT * 0.8, 0.7] for i in range(nb)]
    else:
        hits.append(["airy", it["at"], 0.7])
track = np.zeros((int(SR * (dur + 1)), 2))
for name, at, gain in hits:
    s = KIT[name]()
    i = max(0, int(at * SR))
    s = s[:max(0, len(track) - i)]
    track[i:i + len(s)] += gain * s[:, None]
WAV = OUT + ".sfx.wav"
with wave.open(WAV, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_v, "-i", SRC, "-i", WAV, "-filter_complex",
                f"[2:a]volume={cfg['sfx_volume']}[fx];"
                f"[1:a][fx]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
                "-ac", "2", "-t", f"{dur:.3f}", "-movflags", "+faststart", OUT], check=True)
for f in (tmp_v, WAV):
    os.remove(f)
print(json.dumps({"frames": j, "sec": round(dur, 3), "lines": len(items), "leaks": len(cfg.get("leaks", [])),
                  "sfx_hits": len(hits)}))
