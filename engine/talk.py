#!/usr/bin/env python3
"""Render a vertical seated talk (one person close to the phone) from a spec.

usage: python3 engine/talk.py <spec.json> <source.mp4> <out.mp4> [--still t1,t2,...]   (--still: PNGs only)

Every time in the spec is a SOURCE time in seconds (cuts may be in any order), except "title"[...] and "end_card"[...] lengths.
spec = {
  "cuts":     [[start, end], ...],                 # parts of the source to keep, in order
  "anchor":   [x, y],                              # point that stays put when zooming (the face), 0-1
  "zooms":    [[t, from, to], ...],                # hard change at t, then slow drift until the next one
  "title":    {"sec": 3.1, "tag": "..", "lines": ["..", "*key*"]},
  "captions": [[start, end, "first line|second *key* line"], ...],     # *key* yellow, !key! red
  "steps":    {"at":, "end":, "items": [[t, "text"], ...]},            # numbered list on a dark panel
  "marks":    {"at":, "end":, "score": "১৮/৩০", "label": ".."},        # exam-paper cut-away
  "cards":    [{"kind": "calendar", "at":, "end":, "label":, "days": 7},
               {"kind": "mcq", "at":, "end":, "question":, "options": [4], "picked": 0, "right": 1},
               {"kind": "notifs", "at":, "end":, "items": [[t, "emoji", "title", "text"], ...]},      # phone alerts piling up
               {"kind": "routine", "at":, "end":, "label":, "rows": [["time", "emoji", "text"], ...], "pick": 1},
               {"kind": "usage", "at":, "end":, "label":, "rows": [["app", "time", share 0-1], ...]},      # screen time bars
               {"kind": "timer", "at":, "end":, "minutes": 30, "label":},
               {"kind": "lock", "at":, "end":, "shut": t, "label":}],                              # phone locks at t
  "auto_grade": [0.35, 0.2, 0.62, 0.58],           # face box x0,y0,x1,y1: removes haze and evens out the light
  "end_card": {"sec": 2.4, "lines": ["..", "..", ".."]},
  "caption_style": "promo",                        # white without outline, *key* amber, !key! on an amber box that stamps in
           or "glitch": [start, end, "line 1|*line 2*", t2]: *orange line*, line 2 enters at t2, a leading ~ adds hollow echoes
  "sfx":      [["pop", t, gain], ...]
}
"""
import json
import os
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ENGINE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(sys.argv[1]))
SRC, OUT = sys.argv[2], sys.argv[3]
W, H, FPS, SR = 1080, 1920, 30, 48000
TMP = OUT + ".work"
os.makedirs(TMP, exist_ok=True)
CAP_Y = S.get("caption_y", 1265)                       # centre of captions: under the chin, above the app buttons
YEL, RED, WHITE, INK = (255, 222, 0), (255, 70, 60), (255, 255, 255), (12, 12, 16)
PROMO = S.get("caption_style") == "promo"              # the MCQ Booster promo look (owner's choice, Jan 2027)
GLITCH = S.get("caption_style") == "glitch"            # slanted, colour-split entry (the owner's "কোন চিত্র আঁকবা" Short)
if PROMO or GLITCH:
    YEL, INK = (255, 177, 31), (23, 19, 11)
CUTS = [[round(a * FPS) / FPS, round(b * FPS) / FPS] for a, b in S["cuts"]]
BODY = sum(b - a for a, b in CUTS)
ENDSEC = S.get("end_card", {}).get("sec", 0)
TOTAL = BODY + ENDSEC


def to_out(t):
    """source time -> output time (None when that moment was cut out)"""
    o = 0.0
    for a, b in CUTS:
        if a - 0.04 <= t <= b + 0.04:
            return o + min(max(t, a), b) - a
        o += b - a
    return None


def must(t, what):
    o = to_out(t)
    if o is None:
        sys.exit(f"{what}: source time {t} is inside a part that was cut out")
    return o


CAPS = [(must(c[0], c[2]), must(c[1], c[2]), c[2]) for c in S["captions"]]
LINE2 = {must(c[0], c[2]): must(c[3], c[2]) for c in S["captions"] if len(c) > 3}
ZOOMS = sorted((must(t, "zoom"), a, b) for t, a, b in S["zooms"])


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(os.path.join(ENGINE, "fonts", name), size, layout_engine=ImageFont.Layout.RAQM)


def parse(line):
    """'a *b* !c!' -> [(text, colour)]"""
    out, cur, col = [], "", WHITE
    for i, ch in enumerate(line):
        flip = ch == "*" or (ch == "!" and ("!" in line[i + 1:] or col == RED) and (col == RED or (i == 0 or line[i - 1] == " ")))
        if flip:
            if cur:
                out.append((cur, col))
            cur, col = "", (WHITE if col != WHITE else (YEL if ch == "*" else RED))
        else:
            cur += ch
    return out + ([(cur, col)] if cur else [])


@lru_cache(64)
def promo_block(text, size=90, key=124, maxw=940):
    """White heavy letters, no outline; amber key words; !word! sits on an amber box. Tilted when it has a box."""
    rows, pad = [], 30
    for line in text.split("|"):
        parts, k = [(t.strip(), c) for t, c in parse(line) if t.strip()], 1.0
        while True:
            fs = [(t, c, font("CCAnekBlack.ttf", int((size if c == WHITE else key) * k))) for t, c in parts]
            ws = [f.getlength(t) + (2 * pad if c == RED else 0) for t, c, f in fs]
            gap = 24 * k
            w = sum(ws) + gap * (len(ws) - 1)
            if w <= maxw:
                break
            k *= maxw / w * 0.99
        rows.append((fs, ws, w, gap))
    lh = [int(max(f.size * (1.42 if c == RED else 1.16) for _, c, f in fs)) for fs, *_ in rows]
    im, sh = Image.new("RGBA", (W, sum(lh) + 160)), Image.new("RGBA", (W, sum(lh) + 160))
    d, ds, y = ImageDraw.Draw(im), ImageDraw.Draw(sh), 80
    for (fs, ws, w, gap), h in zip(rows, lh):
        x, big = (W - w) / 2, max(f.size for _, _, f in fs)
        base = y + h / 2 + big * 0.27
        for (t, c, f), wt in zip(fs, ws):
            if c == RED:
                box = (x, base - f.size * 0.93, x + wt, base + f.size * 0.37)
                ds.rounded_rectangle([v + o for v, o in zip(box, (0, 12, 0, 12))], 26, fill=(0, 0, 0, 200))
                d.rounded_rectangle(box, 26, fill=YEL)
                d.text((x + pad, base), t, font=f, fill=INK, anchor="ls")
            else:
                ds.text((x, base + 7), t, font=f, fill=(0, 0, 0, 255), anchor="ls", stroke_width=5, stroke_fill=(0, 0, 0, 255))
                d.text((x, base), t, font=f, fill=c, anchor="ls")
            x += wt + gap
        y += h
    out = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13)), im)
    return out.rotate(3, resample=Image.BICUBIC) if any(c == RED for fs, *_ in rows for _, c, _ in fs) else out


GLX = 60                                               # room for the sideways glitch shift


@lru_cache(64)
def glitch_line(text, cap, hollow=False):
    """One slanted line scaled to 85% of the width (height capped), ink only, on transparent."""
    col = YEL if text.startswith("*") else (251, 253, 251)
    text = text.strip("*")
    latin = text.isascii()
    f = font("Poppins-Black.ttf" if latin else "CCAnekBold.ttf", 300)
    m = Image.new("L", (int(f.getlength(text)) + 400, 640))
    d = ImageDraw.Draw(m)
    if latin:
        d.text((200, 420), text, font=f, fill=255, anchor="ls")
    else:
        x = 200
        for w in text.split():                       # word gaps a little wider than the font's own
            d.text((x, 420), w, font=f, fill=255, anchor="ls")
            x += f.getlength(w + " ") + 26
        k = np.tan(np.radians(11))
        m = m.transform(m.size, Image.AFFINE, (1, k, -k * 420, 0, 1, 0), Image.BICUBIC)
    m = m.crop(m.getbbox())
    k = min(918 / m.width, cap / m.height)
    m = m.resize((int(m.width * k), int(m.height * k)), Image.LANCZOS)
    a = np.pad(np.asarray(m), ((GLX, GLX), (GLX, GLX)))
    if hollow:
        b = (a > 110).astype(np.uint8)
        a = cv2.GaussianBlur((b - cv2.erode(b, np.ones((3, 3), np.uint8))) * 255, (3, 3), 0)
        a = np.clip(a.astype(np.float32) * 2.4, 0, 255).astype(np.uint8)
    return a, col


def glitch_put(f, text, cap, cy, t, t0):
    """Frames 0-4: colours split apart and slices slide; clean from frame 5; echoes drop in after that."""
    echo = text.startswith("~")
    text = text.lstrip("~")
    a, col = glitch_line(text, cap)
    n = int(round((t - t0) * FPS))
    h, w = a.shape
    x, y = (W - w) // 2, int(cy - h / 2)

    def blend(mask, colour, yy, k=1.0):
        y1 = min(H, yy + h)
        if y1 <= yy:
            return
        m = mask[:y1 - yy].astype(np.float32) * (k / 255)
        part = f[yy:y1, x:x + w].astype(np.float32)
        f[yy:y1, x:x + w] = (part * (1 - m[..., None] if m.ndim == 2 else 1 - m) + np.array(colour, np.float32) * (m[..., None] if m.ndim == 2 else m)).astype(np.uint8)

    sh = cv2.GaussianBlur(np.roll(a, 6, 0), (0, 0), 11)
    blend(np.clip(sh.astype(np.float32) * 1.3, 0, 255), (0, 0, 0), y, 0.7)
    if n < 5:
        b = a
        if n < 3:
            rng = np.random.default_rng(n + int(t0 * 100))
            b = a.copy()
            for _ in range(5):
                s0 = int(rng.integers(0, h - 20))
                s1 = s0 + int(rng.integers(14, 46))
                b[s0:s1] = np.roll(b[s0:s1], int(rng.integers(-34, 35)), 1)
        o = (16, 12, 8, 4, 2)[max(0, n)]
        blend(np.stack([np.roll(b, -o, 1), b, np.roll(b, o, 1)], -1), col, y)
    else:
        blend(a, col, y)
        if echo:
            step = h - 2 * GLX + 14
            e, _ = glitch_line(text, cap, True)
            for i, k in ((1, 0.95), (2, 0.5)):
                blend(e, col, y + i * step, k * min(1, max(0, (n - 4 - 2 * i) / 3)))


def glitch_caption(f, c, t, a):
    lines = c.split("|")
    if len(lines) == 1:
        glitch_put(f, c, 190, CAP_Y - (20 if c[0] != "~" else 60), t, a)
    else:
        glitch_put(f, lines[0], 165, CAP_Y - 92, t, a)
        b = LINE2.get(a, a)
        if t >= b - 1e-6:
            glitch_put(f, lines[1], 165, CAP_Y + 104, t, b)


@lru_cache(1)
def promo_shade():
    """Darkens the bottom of the picture so white text reads without an outline."""
    if GLITCH:                                       # the reference fades the lower body to black
        y = np.clip((np.arange(H) - (CAP_Y - 330)) / 420, 0, 1)
        return (1 - 0.8 * y * y * (3 - 2 * y)).astype(np.float32)[:, None, None]
    y = np.clip((np.arange(H) - (CAP_Y - 330)) / 300, 0, 1)
    return (1 - 0.52 * y * y * (3 - 2 * y)).astype(np.float32)[:, None, None]


@lru_cache(1)
def promo_rays():
    return np.random.default_rng(7).random((110, 4)) * (2 * np.pi, 1, 0.9, 1) + (0, 0, 0.35, 0)


def promo_bg(q):
    """Warm dark background with light streaks rushing outwards, as in the promo."""
    yy, xx = np.mgrid[0:H:8, 0:W:8]
    g = np.clip(np.hypot(xx - 540, yy - 900) / 1150, 0, 1)[..., None]
    f = np.where(g < .55, np.array([58, 40, 6]) + (np.array([21, 15, 5]) - np.array([58, 40, 6])) * g / .55,
                 np.array([21, 15, 5]) + (np.array([7, 5, 3]) - np.array([21, 15, 5])) * (g - .55) / .45)
    f = cv2.resize(f.astype(np.float32), (W, H)).astype(np.uint8)
    top = f.copy()
    for a, o, v, k in promo_rays():
        z = (o + (q + 1) * v * .8) % 1
        r0 = 140 + 1300 * z * z
        r1 = r0 + 20 + 260 * z * z
        col = [int(c * (.55 if k > .7 else .16) * z) for c in (YEL if k > .7 else WHITE)]
        cv2.line(top, (int(540 + np.cos(a) * r0), int(900 + np.sin(a) * r0)), (int(540 + np.cos(a) * r1), int(900 + np.sin(a) * r1)),
                 col, int(1 + 7 * z * z), cv2.LINE_AA)
    return np.maximum(f, top)


@lru_cache(64)
def text_block(text, size=92, key=112, maxw=960):
    """Centred lines with a heavy dark outline and soft shadow (readable on the light shirt)."""
    if PROMO:
        return promo_block(text, size, key)
    rows = []
    for line in text.split("|"):
        parts = parse(line)
        k = 1.0
        while True:
            fs = [(t, c, font("CCAnekBlack.ttf", int((key if c != WHITE else size) * k))) for t, c in parts]
            w = sum(f.getlength(t) for t, _, f in fs)
            if w <= maxw:
                break
            k *= maxw / w * 0.99
        rows.append((fs, w))
    lh = [int(max(f.size for _, _, f in fs) * 1.22) for fs, _ in rows]
    im = Image.new("RGBA", (W, sum(lh) + 80))
    sh = Image.new("RGBA", im.size)
    for target in (sh, im):
        d, y = ImageDraw.Draw(target), 40
        for (fs, w), h in zip(rows, lh):
            x = (W - w) / 2
            base = y + h * 0.74
            for t, c, f in fs:
                if target is sh:
                    d.text((x, base + 8), t, font=f, fill=(0, 0, 0, 190), anchor="ls", stroke_width=12, stroke_fill=(0, 0, 0, 190))
                else:
                    d.text((x, base), t, font=f, fill=INK, anchor="ls", stroke_width=10, stroke_fill=INK)
                x += f.getlength(t)
            if target is im:                       # faces after every outline, so outlines never cover letters
                x = (W - w) / 2
                for t, c, f in fs:
                    d.text((x, base), t, font=f, fill=c, anchor="ls")
                    x += f.getlength(t)
            y += h
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), im)


def put(f, im, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.004:
        im = im.resize((max(2, int(im.width * scale)), max(2, int(im.height * scale))), Image.BILINEAR)
    a = np.asarray(im)
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + im.width), min(H, y + im.height)
    if x1 <= x0 or y1 <= y0:
        return
    a = a[y0 - y:y1 - y, x0 - x:x1 - x]
    m = a[..., 3:4].astype(np.float32) * (alpha / 255)
    f[y0:y1, x0:x1] = (f[y0:y1, x0:x1] * (1 - m) + a[..., :3] * m).astype(np.uint8)


def pop(p):
    """0..1 -> scale with a small overshoot"""
    return 1.0 if p >= 1 else 0.72 + 0.28 * (1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2)


def ease(p):
    p = min(1, max(0, p))
    return 1 - (1 - p) ** 3


@lru_cache(None)
def panel(w, h, col=(14, 15, 22, 225), r=44, line=None):
    im = Image.new("RGBA", (w, h))
    ImageDraw.Draw(im).rounded_rectangle((2, 2, w - 3, h - 3), r, fill=col, outline=line, width=4 if line else 0)
    return im


@lru_cache(None)
def step_row(n, text):
    im = Image.new("RGBA", (880, 130))
    d = ImageDraw.Draw(im)
    d.ellipse((18, 15, 118, 115), fill=YEL)
    d.text((68, 88), "০১২৩৪৫"[n], font=font("CCAnekBlack.ttf", 70), fill=INK, anchor="ms")
    d.text((156, 88), text, font=font("CCAnekBlack.ttf", 66), fill=WHITE, anchor="ls")
    return im


@lru_cache(None)
def tag(text, size=54):
    f = font("CCAnekBlack.ttf", size)
    w = int(f.getlength(text)) + 70
    im = panel(w, int(size * 1.75), YEL + (255,), 28).copy()
    ImageDraw.Draw(im).text((w / 2, size * 1.2), text, font=f, fill=INK, anchor="ms")
    return im


@lru_cache(None)
def paper(score, label):
    im = panel(640, 760, (250, 250, 246, 255), 26).copy()
    d = ImageDraw.Draw(im)
    d.text((48, 96), label, font=font("CCAnekBlack.ttf", 56), fill=(30, 32, 44), anchor="ls")
    d.line((48, 124, 592, 124), fill=(200, 200, 205), width=4)
    for i, ok in enumerate((1, 0, 1, 1, 0, 0)):
        y = 185 + i * 62
        d.rounded_rectangle((120, y - 10, 120 + (420, 360, 450, 330, 400, 370)[i], y + 10), 10, fill=(214, 216, 224))
        if ok:
            d.line((56, y, 72, y + 15, 98, y - 18), fill=(30, 160, 80), width=9)
        else:
            d.line((58, y - 16, 92, y + 16), fill=(220, 40, 40), width=9)
            d.line((92, y - 16, 58, y + 16), fill=(220, 40, 40), width=9)
    d.ellipse((135, 555, 505, 740), outline=(220, 40, 40), width=10)
    d.text((320, 680), score, font=font("CCAnekBlack.ttf", 92), fill=(220, 40, 40), anchor="ms")
    return im.rotate(-5, expand=True, resample=Image.BICUBIC)


@lru_cache(None)
def calendar(label, done):
    """Two practice weeks; the first `done` days are ticked."""
    im = panel(860, 620, (250, 250, 246, 255), 30).copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 857, 130), 30, fill=YEL)
    d.text((430, 90), label, font=font("CCAnekBlack.ttf", 66), fill=INK, anchor="ms")
    for i in range(14):
        x, y = 50 + i % 7 * 110, 190 + i // 7 * 190
        d.rounded_rectangle((x, y, x + 96, y + 150), 16, fill=(228, 246, 233) if i < done else (234, 235, 240))
        d.text((x + 48, y + 52), "".join("০১২৩৪৫৬৭৮৯"[int(k)] for k in str(i + 1)), font=font("CCAnekSemi.ttf", 42), fill=(60, 62, 74), anchor="ms")
        if i < done:
            d.line((x + 24, y + 100, x + 42, y + 120, x + 74, y + 78), fill=(30, 160, 80), width=12, joint="curve")
    return im.rotate(2, expand=True, resample=Image.BICUBIC)


@lru_cache(None)
def mcq(question, options, picked, right):
    """One question with the wrong answer crossed in red; right >= 0 also shows the correct one."""
    im = panel(880, 720, (250, 250, 246, 255), 30).copy()
    d = ImageDraw.Draw(im)
    d.text((56, 110), question, font=font("CCAnekBlack.ttf", 62), fill=INK, anchor="ls")
    for i, o in enumerate(options):
        y = 170 + i * 130
        bad, ok = i == picked, i == right
        d.rounded_rectangle((50, y, 830, y + 106), 20, fill=(255, 226, 224) if bad else (222, 246, 229) if ok else (236, 237, 242),
                            outline=(220, 40, 40) if bad else (30, 160, 80) if ok else None, width=7)
        d.text((90, y + 74), o, font=font("CCAnekSemi.ttf", 54), fill=INK, anchor="ls")
        if bad:
            d.line((752, y + 30, 798, y + 76), fill=(220, 40, 40), width=12)
            d.line((798, y + 30, 752, y + 76), fill=(220, 40, 40), width=12)
        if ok:
            d.line((748, y + 54, 768, y + 76, 802, y + 30), fill=(30, 160, 80), width=12, joint="curve")
    return im.rotate(-2, expand=True, resample=Image.BICUBIC)


BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


@lru_cache(None)
def emoji(ch, size):
    im = Image.new("RGBA", (136, 128))
    ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(os.path.join(ENGINE, "assets/emoji/NotoColorEmoji.ttf"), 109), embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * size / im.height), size), Image.LANCZOS)


@lru_cache(None)
def notif(icon, title, text):
    im = panel(900, 176, (250, 250, 252, 250), 44).copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, 146, 146), 30, fill=(232, 234, 242))
    e = emoji(icon, 76)
    im.alpha_composite(e, (88 - e.width // 2, 50))
    d.text((180, 78), title, font=font("CCAnekBlack.ttf", 52), fill=INK, anchor="ls")
    d.text((180, 138), text, font=font("CCAnekSemi.ttf", 42), fill=(95, 98, 112), anchor="ls")
    d.ellipse((836, 36, 866, 66), fill=RED)
    return im


@lru_cache(None)
def routine(label, rows, pick):
    """A day plan; row `pick` is highlighted (-1: none yet)."""
    im = panel(900, 170 + 150 * len(rows), (250, 250, 246, 255), 34).copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 897, 130), 34, fill=YEL)
    d.text((450, 90), label, font=font("CCAnekBlack.ttf", 68), fill=INK, anchor="ms")
    for i, (at, icon, text) in enumerate(rows):
        y, on = 155 + i * 150, i == pick
        d.rounded_rectangle((36, y, 864, y + 130), 24, fill=(222, 246, 229) if on else (236, 237, 242), outline=(30, 160, 80) if on else None, width=7)
        d.text((70, y + 84), at, font=font("CCAnekSemi.ttf", 48), fill=(70, 72, 84), anchor="ls")
        im.alpha_composite(emoji(icon, 70), (400, y + 30))
        d.text((510, y + 86), text, font=font("CCAnekBlack.ttf", 60), fill=INK, anchor="ls")
    return im


@lru_cache(None)
def timer(left, whole, label):
    im = Image.new("RGBA", (1240, 1400))
    d = ImageDraw.Draw(im)
    d.ellipse((40, 40, 1200, 1200), fill=(14, 15, 22, 235))
    d.arc((90, 90, 1150, 1150), 0, 360, fill=(60, 62, 74), width=64)
    d.arc((90, 90, 1150, 1150), -90, -90 + 360 * left / whole, fill=YEL, width=64)
    im = im.resize((620, 700), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((310, 345), f"{left // 60:02d}:{left % 60:02d}".translate(BN), font=font("CCAnekBlack.ttf", 126), fill=WHITE, anchor="ms")
    d.text((310, 435), label, font=font("CCAnekSemi.ttf", 54), fill=YEL, anchor="ms")
    return im


@lru_cache(None)
def phone(shut, label):
    im = Image.new("RGBA", (460, 800))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, 455, 795), 62, fill=(24, 25, 32), outline=(190, 193, 204), width=8)
    d.rounded_rectangle((28, 28, 431, 771), 42, fill=(8, 8, 12) if shut else (70, 110, 220))
    d.rounded_rectangle((170, 48, 290, 74), 13, fill=(24, 25, 32))
    if shut:
        e = emoji("🔒", 220)
        im.alpha_composite(e, (230 - e.width // 2, 240))
        d.text((230, 590), label, font=font("CCAnekBlack.ttf", 60), fill=YEL, anchor="ms")
    else:
        for i, ch in enumerate("💬📸🎮🎵📺🛒"):
            e = emoji(ch, 100)
            im.alpha_composite(e, (135 + 190 * (i % 2) - e.width // 2, 150 + 190 * (i // 2)))
    return im


@lru_cache(40)
def usage(label, rows, p):
    """Screen-time report whose bars grow with p (0-1)."""
    im = panel(900, 190 + 190 * len(rows), (250, 250, 246, 255), 34).copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 897, 130), 34, fill=YEL)
    d.text((450, 90), label, font=font("CCAnekBlack.ttf", 66), fill=INK, anchor="ms")
    for i, (app, time, share) in enumerate(rows):
        y = 170 + i * 190
        d.text((56, y + 62), app, font=font("CCAnekBlack.ttf", 58), fill=INK, anchor="ls")
        col = (30, 160, 80) if app.startswith("পড়া") else (214, 40, 40)          # study time is the good bar
        d.text((844, y + 62), time, font=font("CCAnekBlack.ttf", 54), fill=col, anchor="rs")
        d.rounded_rectangle((56, y + 92, 844, y + 132), 20, fill=(226, 227, 233))
        d.rounded_rectangle((56, y + 92, 56 + max(40, 788 * share * p), y + 132), 20, fill=col)
    return im


def draw_card(f, c, t, a):
    q, cy, rise = t - a, 760, 500 * (1 - ease((t - a) / 0.28))
    k = c["kind"]
    if k == "notifs":                               # newest on top, older ones pushed down
        ts = [must(i[0], "notification") for i in c["items"]]
        for i, (_, icon, title, text) in enumerate(c["items"]):
            if t >= ts[i]:
                below = sum(ease((t - x) / 0.2) for x in ts[i + 1:] if t >= x)
                p = ease((t - ts[i]) / 0.2)
                put(f, notif(icon, title, text), W / 2 + 9 * np.sin(q * 60) * max(0, 1 - (t - ts[i]) / 0.3), 330 + 196 * below - 200 * (1 - p), 1, p)
        return
    if k == "lock":
        shut = must(c["shut"], "lock")
        put(f, phone(t >= shut, c["label"]), W / 2, cy + rise, 1 + (0.06 * max(0, 1 - (t - shut) / 0.2) if t >= shut else 0))
        return
    if k == "calendar":
        im = calendar(c["label"], int(min(c["days"], 1 + q / 0.11)))
    elif k == "mcq":
        im = mcq(c["question"], tuple(c["options"]), c["picked"], c["right"] if q > 0.9 else -1)
    elif k == "usage":
        im = usage(c["label"], tuple(map(tuple, c["rows"])), round(ease((q - 0.2) / 0.9) * 30) / 30)
    elif k == "routine":
        im = routine(c["label"], tuple(map(tuple, c["rows"])), c["pick"] if q > 0.9 else -1)
    else:
        im = timer(int(c["minutes"] * 60 - q * 4), c["minutes"] * 60, c["label"])
    put(f, im, W / 2, cy + rise, 1 + 0.02 * q)


def soft(f, dark):
    s = cv2.GaussianBlur(cv2.resize(f, (135, 240), interpolation=cv2.INTER_AREA), (0, 0), 7)
    return (cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR) * dark).astype(np.uint8)


# gentle grade: lift the face, a little more colour
_x = np.arange(256) / 255.0
LUT = np.clip((_x ** 0.9 * 1.02) * 255, 0, 255).astype(np.uint8)


def measure_light():
    """Haze level and face brightness 5 times a second, smoothed, for auto_grade."""
    path = os.path.join(TMP, "light.json")
    x0, y0, x1, y1 = S["auto_grade"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", SRC, "-vf", "fps=5,scale=108:192", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 192, 108)
    face = v[:, int(y0 * 192):int(y1 * 192), int(x0 * 108):int(x1 * 108)]
    m = np.stack([np.percentile(v, 1, axis=(1, 2)), np.median(face, axis=(1, 2))], 1)
    m = np.stack([np.convolve(np.pad(c, 2, "edge"), np.ones(5) / 5, "valid") for c in m.T], 1)
    json.dump(m.tolist(), open(path, "w"))


@lru_cache(1)
def light():
    return np.array(json.load(open(os.path.join(TMP, "light.json"))))


def graded(raw, src_t):
    if "auto_grade" not in S:
        return cv2.LUT(raw, LUT)
    m = light()
    p = [np.interp(src_t * 5, np.arange(len(m)), c) / 255 for c in m.T]
    b = 0.85 * p[0]
    g = float(np.clip(np.log(S.get("face_level", 0.46)) / np.log(max(0.05, (p[1] - b) / (1 - b))), 0.45, 1.05))
    lut = np.clip(np.clip((_x - b) / (1 - b), 0, 1) ** g * 255, 0, 255).astype(np.uint8)
    return cv2.LUT(raw, lut)


def compose(raw, t, src_t=0.0):
    f = graded(raw, src_t)
    z0 = next((i for i in range(len(ZOOMS) - 1, -1, -1) if t >= ZOOMS[i][0] - 1e-6), 0)
    a, b = ZOOMS[z0][1:]
    end = ZOOMS[z0 + 1][0] if z0 + 1 < len(ZOOMS) else BODY
    z = a + (b - a) * min(1, max(0, (t - ZOOMS[z0][0]) / max(0.1, end - ZOOMS[z0][0])))
    ax, ay = S["anchor"]
    f = cv2.warpAffine(f, np.float32([[z, 0, (1 - z) * ax * W], [0, z, (1 - z) * ay * H]]), (W, H), flags=cv2.INTER_CUBIC)

    ec = S.get("end_card")
    if GLITCH and ec and t >= BODY:
        q = t - BODY
        f = soft(f, 0.34 - 0.24 * ease(q / 0.2))
        for i, txt in enumerate(ec["lines"]):
            if q >= 0.1 + 0.3 * i:
                glitch_put(f, txt, (150, 170, 170, 110)[i], (600, 800, 1020, 1210)[i], q, 0.1 + 0.3 * i)
        return f
    if PROMO and ec and t >= BODY:
        q = t - BODY
        f = (f * (1 - ease(q / 0.2)) + promo_bg(q) * ease(q / 0.2)).astype(np.uint8)
        for txt, size, y, at in ((ec["lines"][0], 170, 690, 0.1), (ec["lines"][1], 120, 920, 0.45), (ec["lines"][2], 84, 1130, 0.8)):
            p = ease((q - at) / 0.2)
            put(f, promo_block(txt, size, size), W / 2, y, 1 + (1.6 if "!" in txt else 0.5) * (1 - p), p)
        return f
    if ec and t >= BODY:
        q = t - BODY
        f = (f * (1 - ease(q / 0.25)) + soft(f, 0.34) * ease(q / 0.25)).astype(np.uint8)
        put(f, text_block(ec["lines"][0], 84, 84), W / 2, 700, pop(q / 0.3), ease(q / 0.2))
        put(f, text_block(ec["lines"][1], 130, 150), W / 2, 880, pop((q - 0.15) / 0.3), ease((q - 0.15) / 0.2))
        put(f, tag(ec["lines"][2], 76), W / 2, 1090 + 8 * np.sin(q * 6), pop((q - 0.35) / 0.3), ease((q - 0.35) / 0.2))
        return f

    mk = S.get("marks")
    if mk:
        a, b = must(mk["at"], "marks"), must(mk["end"], "marks")
        if a <= t < b:
            f = soft(f, 0.42)
            put(f, paper(mk["score"], mk["label"]), W / 2, 760 + 500 * (1 - ease((t - a) / 0.28)), 1 + 0.03 * (t - a))
    for c in S.get("cards", []):
        a, b = must(c["at"], "card"), must(c["end"], "card")
        if a <= t < b:
            f = soft(f, 0.42)
            draw_card(f, c, t, a)
    if PROMO or GLITCH:
        f = (f * promo_shade()).astype(np.uint8)
    st = S.get("steps")
    if st:
        a, b = must(st["at"], "steps"), must(st["end"], "steps")
        if a <= t < b:
            n = len(st["items"])
            al = ease((t - a) / 0.2) * ease((b - t) / 0.15)
            ph = 150 * n + 50
            put(f, panel(940, ph, line=YEL + (255,)), W / 2, CAP_Y + 20, 1, al)
            for i, (at, txt) in enumerate(st["items"]):
                q = t - must(at, "step")
                put(f, step_row(i + 1, txt), W / 2 + 60 * (1 - ease(q / 0.25)), CAP_Y + 20 - ph / 2 + 100 + i * 150, 1, ease(q / 0.2) * al)
    ti = S.get("title")
    t0 = must(ti["at"], "title") if ti and "at" in ti else 0.0
    if ti and t0 <= t < t0 + ti["sec"]:
        al = ease((t0 + ti["sec"] - t) / 0.15) * (ease((t - t0) / 0.1) if t0 else 1)
        put(f, tag(ti["tag"]), W / 2, CAP_Y - 225, 1, al)
        put(f, text_block("|".join(ti["lines"]), 88, 148), W / 2, CAP_Y, 1 + 0.04 * ease((t - t0) / ti["sec"]), al)
    for a, b, c in CAPS:
        if a <= t < b and GLITCH:
            glitch_caption(f, c, t, a)
        elif a <= t < b and PROMO:                     # boxes stamp down from large, plain lines rise
            p = ease((t - a) / 0.14)
            put(f, text_block(c), W / 2, CAP_Y + (0 if "!" in c else 46 * (1 - p)), 1 + (0.9 * (1 - p) if "!" in c else 0), p)
        elif a <= t < b:
            put(f, text_block(c), W / 2, CAP_Y, pop((t - a) / 0.16), ease((t - a) / 0.08))
    return f


def chunk(job):
    i, o0, src0, n = job
    path = os.path.join(TMP, f"v{i:03d}.mp4")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{src0:.4f}", "-i", SRC, "-frames:v", str(n), "-r", str(FPS),
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(S.get("crf", 23)), "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-threads", "2", path],
                           stdin=subprocess.PIPE)
    last = None
    for k in range(n):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if last is None:
            raise RuntimeError(f"no frames at {src0}")
        enc.stdin.write(compose(last, o0 + k / FPS, src0 + k / FPS).tobytes())
    enc.stdin.close()
    dec.stdout.close()
    dec.wait()
    if enc.wait():
        raise RuntimeError("encoder failed")
    return path


def still(t):
    o = 0.0
    for a, b in CUTS:
        if t < o + b - a:
            s = a + t - o
            break
        o += b - a
    else:
        s = CUTS[-1][1] - 2 / FPS
    buf = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{s:.3f}", "-i", SRC, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    p = os.path.join(TMP, f"still_{t:06.2f}.png")
    Image.fromarray(compose(np.frombuffer(buf, np.uint8).reshape(H, W, 3), t, s)).save(p)
    return p


def sfx_track(path):
    rng = np.random.default_rng(7)
    t_ = lambda d: np.arange(int(SR * d)) / SR

    def whoosh():
        t = t_(0.34)
        n = np.convolve(rng.standard_normal(len(t)), np.ones(9) / 9, "same")
        return 0.9 * n * np.sin(np.pi * t / 0.34) ** 2
    def glitch():
        t = t_(0.17)
        n = np.repeat(rng.uniform(-1, 1, len(t) // 24 + 1), 24)[:len(t)]
        return 0.5 * n * (np.sin(2 * np.pi * 31 * t) > -0.2) * np.exp(-t / 0.09)
    kit = {"glitch": glitch, "pop": lambda: 0.5 * np.sin(2 * np.pi * (480 * t_(0.09) + 5500 * t_(0.09) ** 2)) * np.exp(-t_(0.09) / 0.022),
           "whoosh": whoosh,
           "hit": lambda: 0.9 * np.sin(2 * np.pi * (80 * t_(0.5) - 40 * t_(0.5) ** 2)) * np.exp(-t_(0.5) / 0.13),
           "ding": lambda: 0.3 * sum(a * np.sin(2 * np.pi * 1320 * h * t_(0.7)) for h, a in ((1, 1), (2, .4), (3, .2))) * np.exp(-t_(0.7) / 0.18)}
    tr = np.zeros(int(SR * (TOTAL + 1)))
    hits = [(n, must(t, "sfx"), g) for n, t, g in S.get("sfx", [])]
    if ENDSEC:
        hits += [("whoosh", BODY - 0.1, 0.6), ("ding", BODY + 0.35, 0.7)]
    for n, at, g in hits:
        s = kit[n]()
        i = max(0, int(at * SR))
        tr[i:i + len(s)] += g * s[:len(tr) - i]
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(tr, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    if "auto_grade" in S:
        measure_light()
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]
        with ProcessPoolExecutor(4) as ex:
            print("\n".join(ex.map(still, ts)))
        return
    jobs, o = [], 0.0
    for a, b in CUTS:
        n = round((b - a) * FPS)
        for k in range(0, n, 240):
            jobs.append((len(jobs), o + k / FPS, a + k / FPS, min(240, n - k)))
        o += n / FPS
    if ENDSEC:
        jobs.append((len(jobs), o, CUTS[-1][1] - 2 / FPS, round(ENDSEC * FPS)))
    sfx, lst = os.path.join(TMP, "sfx.wav"), os.path.join(TMP, "list.txt")
    sfx_track(sfx)
    with ProcessPoolExecutor(4) as ex:
        parts = list(ex.map(chunk, jobs))
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    fc = "".join(f"[1:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b - a - 0.03:.4f}:d=0.03[a{i}];"
                 for i, (a, b) in enumerate(CUTS))
    fc += "".join(f"[a{i}]" for i in range(len(CUTS))) + (
        f"concat=n={len(CUTS)}:v=0:a=1,highpass=f=80,afftdn=nr=12:nf=-50,acompressor=threshold=-36dB:ratio=3:attack=8:release=150:makeup=4,"
        f"loudnorm=I=-14.5:TP=-2:LRA=7,aresample={SR},apad=pad_dur={ENDSEC}[v];[2:a]volume={S.get('sfx_volume', 0.35)}[fx];"
        "[v][fx]amix=inputs=2:normalize=0:duration=first,volume=3.4dB,alimiter=limit=0.84:level=false[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", SRC, "-i", sfx, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", OUT], check=True)
    print(json.dumps({"out": OUT, "sec": round(TOTAL, 2), "captions": len(CAPS)}))


if __name__ == "__main__":
    main()
