#!/usr/bin/env python3
"""Render one clip from a long class in one of the style-library looks (docs/styles/).

usage: python3 engine/clips.py <spec.json> <source.mp4> <out.mp4>

spec = {
  "start": 406.0, "end": 467.0,          # seconds in the source class
  "style": "D",                          # A B C D E F G H I
  "hook": 16,                            # seconds of heavy editing at the start (captions, zooms, leaks)
  "beats": [                             # caption groups, times relative to clip start
     {"at": 0.4, "spread": 1.6, "hold": 2.4,
      "lines": [[["Pharynx", "key"], ["আর", "w"]], [["Larynx", "alt"]]],
      "sticker": "🫁", "sticker_xy": [1500, 600]}      # optional emoji sticker (1080p coords)
  ],
  "zooms": [[0, 1.0], [3.2, 1.15], [7.5, 1.0]],    # [t, zoom] hard cuts between zoom levels
  "zoom_center": [0.5, 0.45],
  "leaks": [5.0],                                   # flash transitions (t)
  "pulse": [[9.0, "red"]],                          # short colour-grade pulse
  "scene": {"at":.., "end":.., "items":[..]},       # style G diagram card
  "pills": [...], "typewriter": [...],              # style G extras
  "formulas": [...],                                # style I maths overlay
  "sfx": [["boom", 3.0, 0.8]],                      # extra sound hits
  "headlines": [{"at":..,"end":..,"text":"PREMIUM CLASS","sub":"..","x":960,"y":300,"size":150}],  # style F gold 3D slam
  "card": {"at":0,"end":3,"title":"..","chips":["..",".."]},  # style H blue intro card + picture-in-picture
  "dark_intro": {"dur": 2.6, "band": 0.24},         # contrast intro: dark top/bottom bands + punchier contrast
  "audio_fix": true, "target_lufs": -14             # voice clean-up + level (default on; false = untouched)
}
Roles: w = small white lead/tail, key = main punch word, alt = second colour, neg = warning colour.
Voice is untouched (no speed change); SFX are mixed underneath with a limiter.
"""
import json, os, subprocess, sys, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

spec_path, SRC, OUT = sys.argv[1:4]
S = json.load(open(spec_path))
ENGINE = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(ENGINE, "fonts")
TMP = OUT + ".work"
os.makedirs(TMP, exist_ok=True)
SR = 48000


def probe(p):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate", "-of", "json", p],
                                  capture_output=True, text=True).stdout)["streams"][0]
    n, d = o["r_frame_rate"].split("/")
    return o["width"], o["height"], float(n) / float(d)


W, H, FPS = probe(SRC)
DUR = S["end"] - S["start"]
HOOK = min(S.get("hook", 16), DUR)
U = H / 1080.0                      # all layout numbers are designed in 1920x1080 space
PX = lambda v: int(round(v * U))
# libass scales \\fs by the font's win ascent+descent; Bangla display fonts are tall, so correct to em size
from fontTools.ttLib import TTFont as _TT
_o = _TT(os.path.join(FONTS_DIR, "CCAnekBlack.ttf"))
FSK = (_o["OS/2"].usWinAscent + _o["OS/2"].usWinDescent) / _o["head"].unitsPerEm
FS = lambda v: int(round(v * U * FSK))

# ---------------------------------------------------------------- style looks (fill, glow) as RGB hex
LOOK = {
 "A": dict(font="CC Anek Black", shear=-0.18, size=96, small=50, y=0.86, x=0.5, stack=False,
           key=("E3D4FF", "8E5BFF"), alt=("E3D4FF", "8E5BFF"), neg=("FFD0E0", "FF2D55"), w=("FFFFFF", "5B3BB5"),
           pop=False, leak=("ff4fa8", "7a4dff"), sfx="swish"),
 "B": dict(font="CC Anek Black", shear=-0.18, size=88, small=88, y=0.86, x=0.5, stack=False,
           key=("B6FF9E", "19E39A"), alt=("FFE45C", "FFB000"), neg=("FF8A8A", "FF2020"), w=("CFFFE6", "19C79A"),
           pop=False, leak=("ffe08a", "ff9a2e"), sfx="swish"),
 "C": dict(font="CC Anek Black", shear=0.0, size=124, small=56, y=0.86, x=0.5, stack=True,
           key=("FFD400", "FF8A00"), alt=("39E6FF", "0077FF"), neg=("FF3B3B", "B00000"), w=("FFFFFF", "000000"),
           pop=True, leak=("ffffff", "9be7ff"), sfx="pop"),
 "D": dict(font="CC Anek Black", shear=-0.18, size=92, small=92, y=0.86, x=0.5, stack=False,
           key=("FF7BD3", "C800FF"), alt=("FFFFFF", "C800FF"), neg=("FFD36B", "FF8A00"), w=("FFFFFF", "7A00B0"),
           pop=False, leak=("ff7a2e", "ff2e2e"), sfx="swish"),
 "E": dict(font="CC Anek Black", shear=0.0, size=104, small=60, y=0.86, x=0.5, stack=True,
           key=("D4FF3D", "8BFF00"), alt=("39E6FF", "0099FF"), neg=("FF5C5C", "FF0000"), w=("FFFFFF", "000000"),
           pop=True, leak=("ffffff", "c8ff60"), sfx="pop"),
 "G": dict(font="CC Anek Black", shear=0.0, size=110, small=56, y=0.86, x=0.5, stack=True,
           key=("FFC233", "FF7A00"), alt=("4DD8FF", "0066FF"), neg=("FF5C8A", "FF0040"), w=("FFFFFF", "6A5CFF"),
           pop=True, leak=("7af0ff", "6a5cff"), sfx="blip"),
 "I": dict(font="CC Anek Black", shear=-0.18, size=112, small=50, y=0.86, x=0.5, stack=True,
           key=("2E86FF", "FFFFFF"), alt=("2E86FF", "FFFFFF"), neg=("FF4D4D", "FFFFFF"), w=("FFFFFF", "000000"),
           pop=False, outline_key=True, leak=("ffb347", "ff6a00"), sfx="swish"),
 # F Promo Hype: gold punch words, teal tag colour, yellow-green italic subtitle feel (+ "headlines" slam)
 "F": dict(font="CC Anek Black", shear=-0.14, size=100, small=64, y=0.9, x=0.5, stack=False, inline_mix=True,
           key=("FFD54A", "C98A00"), alt=("3EE6D0", "0A8F9E"), neg=("FF6B6B", "C00000"), w=("E6FF8A", "2E4A00"),
           pop=True, leak=("ffffff", "ffd54a"), sfx="pop"),
 # H Announcement: heavy italic, blue headline / green positive / gold money-goal (+ "card" blue intro)
 "H": dict(font="CC Anek Black", shear=-0.18, size=96, small=58, y=0.9, x=0.5, stack=False, inline_mix=True,
           key=("6FB6FF", "0B5CFF"), alt=("7DFF9E", "00B347"), neg=("FFD54A", "D99A00"), w=("FFFFFF", "0B3A8F"),
           pop=False, leak=("9fd0ff", "0b5cff"), sfx="swish"),
}
L = dict(LOOK[S["style"]])
L.update(S.get("look", {}))          # per-clip overrides (e.g. caption x/y)


def ass_col(hexrgb, alpha=0):
    r, g, b = hexrgb[0:2], hexrgb[2:4], hexrgb[4:6]
    return f"&H{alpha:02X}{b}{g}{r}&"


def tstamp(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    return s.replace("{", "(").replace("}", ")")


def reveal_times(b):
    words = [w for line in b["lines"] for w in line]
    lens = np.array([max(2, len(w[0])) for w in words], float)
    return np.concatenate([[0], np.cumsum(lens)[:-1]]) / lens.sum() * b.get("spread", 1.2)


# ---------------------------------------------------------------- captions (ASS, shaped by libass/harfbuzz)
events = []


def add_beat(b):
    at, hold = b["at"], b.get("hold", 2.0)
    end = at + b.get("spread", 1.2) + hold
    cum = reveal_times(b)
    sizes = []
    for line in b["lines"]:
        big = any(r in ("key", "alt", "neg") for _, r in line) if L["stack"] else True
        sizes.append(L["size"] if big else L["small"])
    heights = [s * 1.3 for s in sizes]           # Bangla vowel signs rise above the em box: leave room
    y = L["y"] * 1080 - sum(heights[1:])        # first line top-most; last line sits on y
    k = 0
    for li, line in enumerate(b["lines"]):
        body = ""
        for wi, (txt, role) in enumerate(line):
            role = role if role in ("key", "alt", "neg", "w") else "w"
            ms = int(cum[k] * 1000); k += 1
            sz = sizes[li]
            if L.get("inline_mix") and role == "w":    # one-line layout: lead/tail words smaller than the key word
                sz = L["small"]
            fill = L[role][0]
            tags = [f"\\fs{FS(sz)}", f"\\1c{ass_col(fill)}", "\\alpha&HFF&", f"\\t({ms},{ms + 1},\\alpha&H00&)"]
            if L["pop"]:
                tags += [f"\\t({ms},{ms + 110},\\fscx116\\fscy116)", f"\\t({ms + 110},{ms + 200},\\fscx100\\fscy100)"]
            sep = " \\h" if (L.get("inline_mix") or L["shear"]) else " "   # slanted / mixed sizes need a wider gap
            body += "{" + "".join(tags) + "}" + esc(txt) + (sep if wi < len(line) - 1 else "")
        base = f"\\an2\\pos({PX(L['x'] * 1920)},{PX(y)})\\fax{L['shear']}\\fad(120,180)"
        glow_body = body
        for r in ("key", "alt", "neg", "w"):
            f, g = L[r]
            glow_body = glow_body.replace(f"\\1c{ass_col(f)}", f"\\1c{ass_col(g)}\\3c{ass_col(g)}")
        if L.get("outline_key"):
            events.append((0, at, end, f"{{{base}\\bord{PX(8)}\\blur{PX(2)}\\3c&H00FFFFFF&\\shad0}}" + body))
            events.append((1, at, end, f"{{{base}\\bord{PX(2)}\\3c&H00000000&\\shad{PX(4)}\\4c&H80000000&}}" + body))
        else:
            events.append((0, at, end, f"{{{base}\\bord{PX(11)}\\blur{PX(16)}\\shad0}}" + glow_body))
            events.append((1, at, end, f"{{{base}\\bord{PX(2.5)}\\3c&H00101010&\\blur{PX(1)}\\shad{PX(3)}\\4c&H90000000&}}" + body))
        y += heights[li + 1] if li + 1 < len(sizes) else 0
    return end


def rrect(x, y, w, h, r):
    x, y, w, h, r = (PX(v) for v in (x, y, w, h, r))
    return (f"m {x+r} {y} l {x+w-r} {y} b {x+w} {y} {x+w} {y} {x+w} {y+r} l {x+w} {y+h-r} "
            f"b {x+w} {y+h} {x+w} {y+h} {x+w-r} {y+h} l {x+r} {y+h} b {x} {y+h} {x} {y+h} {x} {y+h-r} "
            f"l {x} {y+r} b {x} {y} {x} {y} {x+r} {y}")


for b in S.get("beats", []):
    add_beat(b)
for p in S.get("pills", []):                      # style G glass badges
    at, end, x, y, txt, col = p["at"], p["end"], p["x"], p["y"], p["text"], p.get("color", "2BD9C8")
    wpx = p.get("w", 80 + 30 * len(txt))
    events.append((2, at, end, f"{{\\an7\\pos(0,0)\\p1\\bord{PX(4)}\\blur{PX(8)}\\1c{ass_col('0E2A33')}\\3c{ass_col(col)}"
                               f"\\1a&H30&\\fad(150,150)}}" + rrect(x, y, wpx, 86, 40)))
    events.append((3, at, end, f"{{\\an5\\pos({PX(x + wpx / 2)},{PX(y + 43)})\\fn{L['font']}\\fs{FS(46)}\\1c&H00FFFFFF&"
                               f"\\bord{PX(1)}\\3c{ass_col(col)}\\blur{PX(1)}\\fad(150,150)}}" + esc(txt)))
for tw in S.get("typewriter", []):                # style G typing line with cursor
    at, txt, cps = tw["at"], tw["text"], tw.get("cps", 14)
    end = tw.get("end", at + len(txt) / cps + 1.5)
    n = len(txt)
    for j in range(2, n + 2, 2):
        t0 = at + j / cps
        t1 = at + (j + 2) / cps if j + 2 <= n else end
        events.append((3, t0, t1, f"{{\\an2\\pos({PX(960)},{PX(1020)})\\fn{L['font']}\\fs{FS(46)}\\1c{ass_col('FFD6F5')}"
                                   f"\\bord{PX(3)}\\3c{ass_col('7A1FFF')}\\blur{PX(4)}}}" + esc(txt[:j]) + "|"))
        if t1 >= end:
            break
for f in S.get("formulas", []):                   # style I drifting maths
    for txt, x0, y0, x1, y1, sz in f["items"]:
        events.append((0, f["at"], f["end"], f"{{\\an5\\move({PX(x0)},{PX(y0)},{PX(x1)},{PX(y1)})\\fnDejaVu Serif\\i1"
                                              f"\\fs{PX(sz)}\\1c&H00FFFFFF&\\1a&H40&"
                                              + (f"\\1a&H00&\\bord{PX(4)}\\3c&H00301A08&\\shad{PX(3)}"   # light backgrounds
                                                 if f.get("outline") else "\\bord0\\shad0")
                                              + f"\\blur{PX(0.6)}"
                                              f"\\fad(400,500)}}" + esc(txt)))

for hl in S.get("headlines", []):                 # style F gold 3D headline: slams in letter-sized, holds, fades
    at, end, txt = hl["at"], hl["end"], hl["text"]
    x, y, sz = hl.get("x", 960), hl.get("y", 300), hl.get("size", 150)
    pos = f"\\an5\\pos({PX(x)},{PX(y)})\\fn{L['font']}\\fs{FS(sz)}\\fad(60,250)"
    slam = f"\\fscx160\\fscy160\\t(0,180,\\fscx100\\fscy100)"
    for k in range(10, 0, -2):                    # dark extrusion = stacked offset copies
        events.append((4, at, end, f"{{\\an5\\pos({PX(x + k * 1.2)},{PX(y + k * 1.6)})\\fn{L['font']}\\fs{FS(sz)}"
                                   f"\\fad(60,250){slam}\\1c&H00104A6B&\\bord0\\shad0}}" + esc(txt)))
    events.append((5, at, end, f"{{{pos}{slam}\\1c&H0030C8FF&\\3c&H00007ACC&\\bord{PX(4)}\\blur{PX(1)}\\shad0"
                               f"\\t(180,600,\\1c&H0060E0FF&)}}" + esc(txt)))
    if hl.get("sub"):
        events.append((5, at + 0.35, end, f"{{\\an5\\pos({PX(x)},{PX(y + sz * 0.85)})\\fn{L['font']}\\fs{FS(sz * 0.36)}"
                                          f"\\1c&H00FFFFFF&\\3c&H00402000&\\bord{PX(3)}\\fad(200,250)}}" + esc(hl["sub"])))
card = S.get("card")                               # style H blue intro card text (picture drawn in frame loop)
if card:
    events.append((6, card["at"] + 0.25, card["end"] - 0.15,
                   f"{{\\an4\\pos({PX(110)},{PX(330)})\\fn{L['font']}\\fax-0.18\\fs{FS(card.get('size', 104))}"
                   f"\\1c&H00FFFFFF&\\3c&H00FF5C0B&\\bord{PX(5)}\\blur{PX(3)}\\move({PX(-300)},{PX(330)},{PX(110)},{PX(330)},0,300)"
                   f"\\fad(0,150)}}" + esc(card["title"])))
    for i, chip in enumerate(card.get("chips", [])):
        t0 = card["at"] + 0.7 + 0.35 * i
        y0 = 470 + 110 * i
        events.append((6, t0, card["end"] - 0.15, f"{{\\an7\\pos(0,0)\\p1\\1c&H00FF8A1F&\\1a&H20&\\bord0\\fad(120,150)}}"
                                                  + rrect(110, y0, 70 + 34 * len(chip), 84, 18)))
        events.append((7, t0, card["end"] - 0.15, f"{{\\an4\\pos({PX(140)},{PX(y0 + 42)})\\fn{L['font']}\\fs{FS(48)}"
                                                  f"\\1c&H00FFFFFF&\\bord0\\shad0\\fad(120,150)}}" + esc(chip)))

ASS = os.path.join(TMP, "caps.ass")
with open(ASS, "w", encoding="utf-8") as fh:
    fh.write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
             "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
             "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
             "MarginL, MarginR, MarginV, Encoding\n"
             f"Style: Default,{L['font']},{PX(80)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,2,2,40,40,40,1\n\n"
             "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    for layer, a, e, txt in sorted(events, key=lambda z: (z[1], z[0])):
        fh.write(f"Dialogue: {layer},{tstamp(a)},{tstamp(e)},Default,,0,0,0,,{txt}\n")

# ---------------------------------------------------------------- hook picture: zooms, leaks, pulses, stickers, scene
YY, XX = np.mgrid[0:H // 8, 0:W // 8].astype(np.float32) * 8


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


_leak = {}


def leak_layer(p):
    key = round(p, 3)
    a = np.sin(np.pi * p) ** 1.1
    c1, c2 = hexrgb(L["leak"][0]), hexrgb(L["leak"][1])
    x1 = -0.4 * W + 1.8 * W * p
    x2 = 1.3 * W - 1.6 * W * p
    g1 = np.exp(-(((XX - x1) / (0.55 * W)) ** 2 + ((YY - 0.35 * H) / (0.7 * H)) ** 2))
    g2 = np.exp(-(((XX - x2) / (0.45 * W)) ** 2 + ((YY - 0.8 * H) / (0.5 * H)) ** 2))
    small = (np.clip(g1[..., None] * c1 * 1.9 + g2[..., None] * c2 * 1.4, 0, 1) * a * 255).astype(np.uint8)
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)


PULSE = {"red": (255, 40, 40), "blue": (40, 90, 255), "white": (255, 255, 255)}
zooms = S.get("zooms", [[0, 1.0]])
cx, cy = S.get("zoom_center", [0.5, 0.45])
_emo = {}


def emoji_img(ch, px):
    key = (ch, px)
    if key not in _emo:
        f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
        im = Image.new("RGBA", (180, 180))
        ImageDraw.Draw(im).text((90, 90), ch, font=f, embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox()).resize((px, px), Image.LANCZOS)
        _emo[key] = im
    return _emo[key]


_fonts = {}


def pil_font(file, size):
    k = (file, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(FONTS_DIR, file), size, layout_engine=ImageFont.Layout.RAQM)
    return _fonts[k]


def scene_frame(t, sc):
    """Style G diagram card: dark navy space, arrows / labels / icons drawn on over time."""
    img = Image.new("RGB", (W, H), (6, 12, 36))
    d = ImageDraw.Draw(img, "RGBA")
    for r in range(8, 0, -1):
        d.ellipse([W * (0.5 - 0.08 * r), H * (0.45 - 0.1 * r), W * (0.5 + 0.08 * r), H * (0.45 + 0.1 * r)],
                  fill=(25, 60, 140, 9))
    p = t - sc["at"]
    for it in sc["items"]:
        q = float(np.clip((p - it["from"]) / max(1e-3, it.get("dur", 0.4)), 0, 1))
        if q <= 0:
            continue
        col = tuple(int(c * 255) for c in hexrgb(it.get("color", "FFFFFF")))
        if it["kind"] == "arrow":
            (x0, y0), (x1, y1) = it["a"], it["b"]
            xe, ye = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            for wdt, al in ((26, 50), (10, 255)):
                d.line([(x0 * U, y0 * U), (xe * U, ye * U)], fill=col + (al,), width=int(wdt * U))
            if q >= 1:
                ang = np.arctan2(y1 - y0, x1 - x0)
                for s in (2.55, -2.55):
                    d.line([(x1 * U, y1 * U), ((x1 + 42 * np.cos(ang + s)) * U, (y1 + 42 * np.sin(ang + s)) * U)],
                           fill=col + (255,), width=int(10 * U))
        elif it["kind"] == "label":
            font = pil_font(it.get("file", "CCAnekBlack.ttf"), int(it["size"] * U))
            a = int(255 * q)
            glow = Image.new("RGBA", (W, H))
            ImageDraw.Draw(glow).text((it["x"] * U, it["y"] * U), it["text"], font=font, fill=col + (a,), anchor="mm",
                                      stroke_width=int(6 * U), stroke_fill=col + (a,))
            from PIL import ImageFilter
            glow = glow.filter(ImageFilter.GaussianBlur(14 * U))
            img.paste(glow, (0, 0), glow)
            d = ImageDraw.Draw(img, "RGBA")
            d.text((it["x"] * U, it["y"] * U), it["text"], font=font, fill=(255, 255, 255, a), anchor="mm",
                   stroke_width=int(3 * U), stroke_fill=col + (a,))
        elif it["kind"] == "emoji":
            s = 0.5 + 0.5 * q
            em = emoji_img(it["text"], max(8, int(it["size"] * U * s)))
            img.paste(em, (int(it["x"] * U - em.width / 2), int(it["y"] * U - em.height / 2)), em)
    return np.asarray(img)


stickers = []
for b in S.get("beats", []):
    if b.get("sticker"):
        a0 = b["at"] + b.get("spread", 1.2) * 0.6
        stickers.append((a0, b["at"] + b.get("spread", 1.2) + b.get("hold", 2.0), b["sticker"],
                         b.get("sticker_xy", [1600, 560])))
scene = S.get("scene")


def zoom_at(t):
    z = zooms[0][1]
    for t0, zz in zooms:
        if t >= t0:
            z = zz
    return z


_grid = None


def card_frame(t, f, c):
    """Style H intro: footage shrinks into a framed picture-in-picture on a blue tech grid, then grows back."""
    global _grid
    if _grid is None:
        g = np.zeros((H, W, 3), np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        g[:] = (8, 28, 92)
        g += (np.exp(-(((xx - 0.72 * W) / (0.6 * W)) ** 2 + ((yy - 0.4 * H) / (0.7 * H)) ** 2))[..., None]
              * np.array([20, 70, 160], np.float32))
        step = PX(64)
        g[::step, :] += (18, 60, 120); g[:, ::step] += (18, 60, 120)
        _grid = np.clip(g, 0, 255).astype(np.uint8)
    p = t - c["at"]; d = c["end"] - c["at"]
    e = min(1.0, p / 0.4, (d - p) / 0.4)
    e = 0.5 - 0.5 * np.cos(np.pi * max(0.0, e))     # ease 0..1
    s = 1 - 0.42 * e                                 # footage scale
    w, h = int(W * s), int(H * s)
    x0 = int((W - w) * (0.5 + 0.42 * e)); y0 = int((H - h) * 0.5)
    out = _grid.copy() if e > 0 else f.copy()
    small = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    b = PX(8) if e > 0 else 0
    if b:
        cv2.rectangle(out, (x0 - b, y0 - b), (x0 + w + b, y0 + h + b), (110, 190, 255), -1)
    out[y0:y0 + h, x0:x0 + w] = small
    return out


dark = S.get("dark_intro")


def dark_frame(t, f, dk):
    """Contrast intro: deep top/bottom shade bands + punchier contrast for the first seconds, easing out."""
    a = min(1.0, (dk["dur"] - t) / 0.6)              # fade out over the last 0.6 s
    a = max(0.0, a) * dk.get("strength", 1.0)
    if a <= 0:
        return f
    g = f.astype(np.float32)
    c = 1 + 0.22 * a                                 # contrast around mid-grey, slight crush of blacks
    g = (g - 128) * c + 128 - 10 * a
    luma = g.mean(axis=2, keepdims=True)
    g = luma + (g - luma) * (1 + 0.12 * a)           # a touch more saturation
    yy = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    band = dk.get("band", 0.24)
    m = np.clip(1 - yy / band, 0, 1) ** 1.3 + np.clip((yy - (1 - band)) / band, 0, 1) ** 1.3
    g *= 1 - 0.82 * a * np.clip(m, 0, 1)
    return np.clip(g, 0, 255).astype(np.uint8)


hook_v = os.path.join(TMP, "hook.mp4")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{S['start']:.3f}", "-i", SRC, "-t", f"{HOOK:.3f}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", f"{FPS}", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                        "-pix_fmt", "yuv420p", hook_v], stdin=subprocess.PIPE)
j = 0
NB = W * H * 3
while True:
    buf = dec.stdout.read(NB)
    if len(buf) < NB:
        break
    t = j / FPS
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    z = zoom_at(t)
    if z > 1.001:
        M = np.float32([[z, 0, (1 - z) * cx * W], [0, z, (1 - z) * cy * H]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
    if scene and scene["at"] <= t < scene["end"]:
        f = scene_frame(t, scene)
    if card and card["at"] <= t < card["end"]:
        f = card_frame(t, f, card)
    if dark and t < dark["dur"]:
        f = dark_frame(t, f, dark)
    for t0 in S.get("leaks", []):
        p = (t - t0) / 0.5
        if 0 <= p <= 1:
            lk = leak_layer(p)
            f = 255 - cv2.multiply(255 - f, 255 - lk, scale=1 / 255)
    for t0, col in S.get("pulse", []):
        p = (t - t0) / 0.35
        if 0 <= p <= 1:
            a = float(np.sin(np.pi * p) * 0.45)
            f = cv2.addWeighted(f, 1 - a, np.full_like(f, PULSE[col]), a, 0)
    act = [s for s in stickers if s[0] <= t < s[1]]
    if act:
        im = Image.fromarray(np.ascontiguousarray(f))
        for a0, a1, ch, (x, y) in act:
            q = min(1.0, (t - a0) / 0.18)
            s = 0.4 + 0.8 * q if q < 1 else 1.0
            em = emoji_img(ch, max(8, int(140 * U * s)))
            im.paste(em, (int(x * U - em.width / 2), int(y * U - em.height / 2)), em)
        f = np.asarray(im)
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
    j += 1
enc.stdin.close(); enc.wait(); dec.wait()

# ---------------------------------------------------------------- SFX (synthesised; same kit family as youtube_intro.py)
rng = np.random.default_rng(7)


def env(m, attack, decay):
    t = np.arange(m) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def sweep_noise(d, f0, f1, q=0.35):
    m = int(SR * d); out = np.zeros(m); blk = int(SR * 0.02); src = rng.standard_normal(m + 2 * blk)
    for i in range(0, m, blk):
        fc_ = f0 * (f1 / f0) ** (i / m); seg = src[i:i + 2 * blk]
        sp = np.fft.rfft(seg * np.hanning(len(seg))); fr_ = np.fft.rfftfreq(len(seg), 1 / SR)
        sp *= np.exp(-((np.log(fr_ + 1) - np.log(fc_)) / q) ** 2)
        y = np.fft.irfft(sp, len(seg)); out[i:i + len(y)] += y[:max(0, m - i)]
    return out / (np.abs(out).max() + 1e-9)


def swish():
    m = int(SR * 0.22); return 0.35 * sweep_noise(0.22, 2500, 7000) * np.sin(np.linspace(0, np.pi, m)) ** 1.5


def swoosh():
    m = int(SR * 0.32)
    return 0.7 * sweep_noise(0.32, 500, 6000) * (np.linspace(0, 1, m) ** 1.6) * np.exp(-np.linspace(0, 1, m) * 0.5)


def pop():
    m = int(SR * 0.09); t = np.arange(m) / SR
    return 0.45 * np.sin(2 * np.pi * (520 * t + 7000 * t * t)) * env(m, 0.001, 0.025)


def blip():
    m = int(SR * 0.07); t = np.arange(m) / SR
    return 0.22 * np.sign(np.sin(2 * np.pi * 1400 * t)) * env(m, 0.001, 0.02)


def sparkle():
    hm = int(SR * 0.35); t = np.arange(hm) / SR; out = np.zeros(int(SR * 0.9))
    for k, fq in enumerate([2093, 2637, 3136, 3520, 4186]):
        tone = sum(a * np.sin(2 * np.pi * fq * h * t) for h, a in [(1, 1), (2.76, 0.5), (5.4, 0.35)]) * env(hm, 0.001, 0.07)
        i = int(SR * 0.095 * k); out[i:i + hm] += 0.28 * tone
    return out


def boom():
    m = int(SR * 0.5); t = np.arange(m) / SR
    return 0.8 * np.sin(2 * np.pi * (70 * t - 35 * t * t)) * env(m, 0.002, 0.15)


def riser():
    m = int(SR * 1.2)
    return 0.35 * sweep_noise(1.2, 300, 4000) * np.linspace(0, 1, m) ** 2


KIT = {"swish": swish, "swoosh": swoosh, "pop": pop, "blip": blip, "sparkle": sparkle, "boom": boom, "riser": riser}
hits = [list(h) for h in S.get("sfx", [])]
for t0 in S.get("leaks", []):
    hits += [["swoosh", t0 - 0.25, 0.6], ["sparkle", t0, 0.45]]
for t0, _ in S.get("pulse", []):
    hits.append(["boom", t0, 0.7])
for b in S.get("beats", []):
    if L["sfx"] in ("pop", "blip"):
        for c in reveal_times(b):
            hits.append([L["sfx"], b["at"] + c, 0.5])
    else:
        hits.append(["swish", b["at"], 0.8])
    if b.get("sticker"):
        hits.append(["pop", b["at"] + b.get("spread", 1.2) * 0.6, 0.8])
if scene:
    hits += [["swoosh", scene["at"] - 0.25, 0.7], ["riser", scene["at"], 0.5]]
for hl in S.get("headlines", []):
    hits += [["riser", hl["at"] - 1.1, 0.35], ["boom", hl["at"], 0.8]]
if card:
    hits += [["swoosh", card["at"], 0.7]] + [["sparkle", card["at"] + 0.7 + 0.35 * i, 0.3]
                                            for i in range(len(card.get("chips", [])))]
if dark:
    hits.append(["boom", 0.0, 0.5])
track = np.zeros((int(SR * (DUR + 1)), 2))
for name, at, gain in hits:
    s = KIT[name]()
    i = max(0, int(at * SR)); s = s[:max(0, len(track) - i)]
    track[i:i + len(s), 0] += gain * s; track[i:i + len(s), 1] += gain * s
WAV = os.path.join(TMP, "sfx.wav")
with wave.open(WAV, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())

# ---------------------------------------------------------------- assemble: edited hook + clean rest, captions, voice + SFX
# Voice clean-up (owner asked, Dec 2026): cut rumble, light de-hiss, gentle compression so shouts and soft words
# sit closer, then even the level to -14 LUFS (social standard) with true peak under -1.5 dB. No speed/pitch change.
VOICE_FIX = ("" if S.get("audio_fix", True) is False else
             ",highpass=f=70,afftdn=nr=8:nf=-46:tn=1,"
             "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=220:makeup=1.6,"
             f"loudnorm=I={S.get('target_lufs', -14)}:TP=-1.5:LRA=7,aresample={SR}")
pre = max(0.0, S["start"] - 3)
rs, re_ = S["start"] + HOOK - pre, S["end"] - pre
a0, a1 = S["start"] - pre, S["end"] - pre
fc = (f"[0:v]setpts=PTS-STARTPTS,fps={FPS}[h];"
      f"[1:v]trim=start={rs:.3f}:end={re_:.3f},setpts=PTS-STARTPTS,fps={FPS}[r];"
      f"[h][r]concat=n=2:v=1:a=0,ass={ASS}:fontsdir={FONTS_DIR}[v];"
      f"[1:a]atrim=start={a0:.3f}:end={a1:.3f},asetpts=PTS-STARTPTS,aresample={SR}{VOICE_FIX}[voice];"
      f"[2:a]volume={S.get('sfx_volume', 0.6)}[fx];"
      f"[voice][fx]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false,"
      f"afade=t=out:st={DUR - 0.4:.3f}:d=0.4[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", hook_v, "-ss", f"{pre:.3f}", "-i", SRC, "-i", WAV,
                "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "18", "-pix_fmt", "yuv420p", "-r", f"{FPS}", "-c:a", "aac", "-b:a", "192k",
                "-t", f"{DUR:.3f}", "-movflags", "+faststart", OUT], check=True)
print(json.dumps({"out": OUT, "sec": round(DUR, 2), "hook": HOOK, "beats": len(S.get("beats", [])), "sfx": len(hits)}))
