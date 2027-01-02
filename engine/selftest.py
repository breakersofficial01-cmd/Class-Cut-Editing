#!/usr/bin/env python3
"""Check that this machine can edit: makes a small fake class video and runs every tool on it.

Usage: python3 engine/selftest.py [work_dir]      (about a minute; no network, no real footage)
The intro is rendered with a stand-in font when the licensed Li Ador files are missing.
"""
import json
import os
import subprocess
import sys
import tempfile

E = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="selftest_")
os.makedirs(W, exist_ok=True)
p = lambda n: os.path.join(W, n)
fails = []


def run(name, args, out=None, dur=None, size=None):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    why = (r.stderr or r.stdout).strip()[-600:] if r.returncode else ""
    if not why and out and not (os.path.exists(out) and os.path.getsize(out)):
        why = "no output file"
    if not why and dur:
        o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "format=duration:stream=width,height", "-of", "json", out],
                                      capture_output=True, text=True).stdout)
        got, st = float(o["format"]["duration"]), o["streams"][0]
        if abs(got - dur) > 0.15:
            why = f"length {got:.2f}s, expected {dur:.2f}s"
        if size and (st["width"], st["height"]) != size:
            why = f"size {st['width']}x{st['height']}, expected {size}"
    print(f"{'FAIL' if why else 'ok  '}  {name}" + (f"\n      {why}" if why else ""), flush=True)
    if why:
        fails.append(name)


# 8 s "class": moving test picture, tone "speech" with pauses at 2.0-3.0 and 5.0-6.0
src = p("src.mp4")
run("make test video", ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=8",
                        "-f", "lavfi", "-i", "sine=f=220:r=48000:d=8", "-af",
                        "volume='if(between(t,2,3)+between(t,5,6),0,1)':eval=frame", "-c:v", "libx264", "-preset",
                        "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", src], src, 8)

# style renderers
spec = {"start": 1, "end": 7, "hook": 5, "leaks": [2.0], "pulse": [[3.5, "red"]], "zooms": [[0, 1], [2, 1.15]],
        "beats": [{"at": 0.3, "hold": 2, "lines": [[["গলবিল =", "w"], ["Pharynx", "key"]]], "sticker": "🫁"}]}
for st in "ABCDEGI":
    json.dump({**spec, "style": st}, open(p(f"{st}.json"), "w"), ensure_ascii=False)
    run(f"clips.py style {st}", [sys.executable, f"{E}/clips.py", p(f"{st}.json"), src, p(f"style_{st}.mp4")],
        p(f"style_{st}.mp4"), 6, (1280, 720))
intro = {"zooms": [[0, 4, 1.2, 1.3, 640, 360], [4, 8, 1.1, 1.0, 640, 360]], "leaks": [[4, "yellow"]], "captions": [
    {"setup_at": 0.2, "punch_at": 1, "end": 3.5, "setup": "আজকের টপিক হচ্ছে", "punch": "[l]নতুন[/l] তরুণাস্থি",
     "color": "yellow", "sticker": "🦴"}]}
house = json.load(open(f"{E}/style/house_style.json"))["caption_style"]["fonts"]
if not all(os.path.exists(f"{E}/fonts/{f}") for f in house.values()):
    print("note  Li Ador Noirrit fonts are missing: testing the intro with CCAnek (ask the owner before a real intro)")
    intro["caption_style"] = {"fonts": {"bold": "CCAnekBlack.ttf", "regular": "CCAnekSemi.ttf",
                                        "light": "CCAnekSemi.ttf"}}
json.dump(intro, open(p("intro.json"), "w"), ensure_ascii=False)
run("youtube_intro.py", [sys.executable, f"{E}/youtube_intro.py", p("intro.json"), src, p("intro.mp4")],
    p("intro.mp4"), 8, (1280, 720))
run("analyze.py", [sys.executable, f"{E}/analyze.py", src, p("an")], p("an/contact.png"))

# toolbox
T = [sys.executable, f"{E}/toolbox.py"]
json.dump([[0.2, 0.9, "আজকের"], [0.9, 1.8, "টপিক"], [3.1, 4.5, "তরুণাস্থি"]], open(p("words.json"), "w"))
run("probe", [*T, "probe", src])
run("pauses", [*T, "pauses", src])
run("cut + snap", [*T, "cut", src, p("cut.mp4"), "--start", 2.2, "--end", 5.9, "--snap", 1], p("cut.mp4"), 3)
run("join", [*T, "join", p("join.mp4"), src, p("cut.mp4")], p("join.mp4"), 11)
run("vertical blur", [*T, "vertical", src, p("v1.mp4")], p("v1.mp4"), 8, (1080, 1920))
run("vertical crop", [*T, "vertical", src, p("v2.mp4"), "--mode", "crop", "--x", 0.3], p("v2.mp4"), 8, (1080, 1920))
run("jumpcut", [*T, "jumpcut", src, p("jc.mp4")], p("jc.mp4"), 6.4)
run("speed", [*T, "speed", src, p("sp.mp4"), 1.25], p("sp.mp4"), 6.4)
run("srt", [*T, "srt", p("words.json"), p("s.srt")], p("s.srt"))
run("burn", [*T, "burn", src, p("s.srt"), p("burn.mp4")], p("burn.mp4"), 8)
run("clean", [*T, "clean", src, p("clean.mp4")], p("clean.mp4"), 8)
run("music", [*T, "music", src, p("cut.mp4"), p("music.mp4")], p("music.mp4"), 8)
run("compress", [*T, "compress", src, p("small.mp4"), "--mb", 1], p("small.mp4"), 8)
run("frame", [*T, "frame", src, p("f.png"), "--at", 2], p("f.png"))
if os.path.exists(p("small.mp4")) and os.path.getsize(p("small.mp4")) > 1048576:
    fails.append("compress over its size limit")

print(f"\n{'FAILED: ' + ', '.join(fails) if fails else 'All good'}   (files in {W})")
sys.exit(bool(fails))
