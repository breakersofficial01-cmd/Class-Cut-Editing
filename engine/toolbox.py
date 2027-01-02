#!/usr/bin/env python3
"""General editing toolbox: everything that is not a house-style render (youtube_intro.py / clips.py).

  python3 engine/toolbox.py <command> --help

  probe     size, fps, length, loudness                     probe in.mp4
  pauses    list the pauses in the speech                   pauses in.mp4 [--near 61.5]
  cut       frame-accurate cut, can snap to pauses          cut in.mp4 out.mp4 --start 61 --end 125 --snap 1.5
  join      join clips (size and fps of the first)          join out.mp4 a.mp4 b.mp4 ...
  vertical  16:9 -> 9:16 (fit on blur, or crop)             vertical in.mp4 out.mp4 [--mode crop --x 0.3]
  jumpcut   remove long silences                            jumpcut in.mp4 out.mp4 [--longer 0.6 --keep 0.2]
  speed     change speed, pitch kept                        speed in.mp4 out.mp4 1.1
  srt       transcribe.py words.json -> .srt                srt words.json out.srt
  burn      burn an .srt with a Bangla font                 burn in.mp4 subs.srt out.mp4 [--font NotoSansBengali-Black.ttf]
  clean     reduce hiss/hum and set loudness                clean in.mp4 out.mp4 [--lufs -14]
  music     background music that ducks under the voice     music in.mp4 track.mp3 out.mp4 [--db -20]
  compress  fit a size limit (Drive connector: ~7 MB)       compress in.mp4 out.mp4 --mb 6.5
  frame     save one full-size frame                        frame in.mp4 out.png --at 12.5

House-style intros and clips keep the teacher's voice untouched: use speed / jumpcut / clean / music only
when the owner asks for them.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ENGINE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(ENGINE, "fonts")
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k"]
FAST = ["-movflags", "+faststart"]


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def log_of(src, *args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", src, *args, "-f", "null", "-"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-800:])
    return r.stderr


def probe(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", src],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"cannot read {src}: {r.stderr.strip()}")
    o = json.loads(r.stdout)
    v = next((s for s in o["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        sys.exit(f"{src} has no video stream")
    n, d = map(int, v["r_frame_rate"].split("/"))
    return {"w": v["width"], "h": v["height"], "fps": n / d, "rate": v["r_frame_rate"],
            "dur": float(o["format"]["duration"]), "audio": any(s["codec_type"] == "audio" for s in o["streams"])}


def need_audio(src):
    p = probe(src)
    if not p["audio"]:
        sys.exit(f"{src} has no audio; this command needs it")
    return p


def pauses(src, min_len=0.25):
    """[(start, end)] of silences, threshold relative to the clip's own loudness."""
    dur = need_audio(src)["dur"]
    mean = float(re.search(r"mean_volume: (-?[\d.]+)", log_of(src, "-vn", "-af", "volumedetect")).group(1))
    log = log_of(src, "-vn", "-af", f"silencedetect=noise={mean - 14:.1f}dB:d={min_len}")
    st = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", log)]
    return list(zip(st, en + [dur] * (len(st) - len(en))))


def esc(path):
    """Quote a path for use as a filter option."""
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace(",", "\\,")


def c_probe(a):
    p = probe(a.src)
    if p["audio"]:
        log = log_of(a.src, "-vn", "-af", "ebur128=peak=true")
        p["lufs"] = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", log)[-1])
        p["peak_db"] = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)[-1])
    print(json.dumps(p, indent=1))


def c_pauses(a):
    ps = pauses(a.src)
    if a.near is not None:
        ps = sorted(ps, key=lambda p: abs(sum(p) / 2 - a.near))[:5]
    for s, e in ps:
        print(f"{s:9.2f} - {e:9.2f}   middle {(s + e) / 2:9.2f}   ({e - s:.2f}s)")


def c_cut(a):
    p = probe(a.src)
    s, e = a.start, min(a.end if a.end is not None else p["dur"], p["dur"])
    if a.snap:
        mids = [(x + y) / 2 for x, y in pauses(a.src)]

        def snap(t):
            near = [m for m in mids if abs(m - t) <= a.snap]
            return min(near, key=lambda m: abs(m - t)) if near else t
        s, e = snap(s) if s > 0 else s, snap(e) if e < p["dur"] else e
    if e <= s:
        sys.exit(f"end ({e:.2f}) must be after start ({s:.2f})")
    ff("-ss", f"{s:.3f}", "-i", a.src, "-t", f"{e - s:.3f}", *X264, *AAC, *FAST, a.out)
    print(json.dumps({"start": round(s, 3), "end": round(e, 3), "shift": round(s - a.start, 3)}))


def c_join(a):
    p = need_audio(a.clips[0])
    for c in a.clips[1:]:
        need_audio(c)
    fc, tags = "", ""
    for i in range(len(a.clips)):
        fc += (f"[{i}:v]scale={p['w']}:{p['h']}:force_original_aspect_ratio=decrease,"
               f"pad={p['w']}:{p['h']}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={p['rate']},format=yuv420p[v{i}];"
               f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}];")
        tags += f"[v{i}][a{i}]"
    ff(*[x for c in a.clips for x in ("-i", c)], "-filter_complex",
       f"{fc}{tags}concat=n={len(a.clips)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", *X264, *AAC, *FAST, a.out)


def c_vertical(a):
    if a.mode == "crop":
        vf = f"[0:v]crop=trunc(ih*9/16/2)*2:ih:(iw-ow)*{a.x}:0,scale=1080:1920,setsar=1[v]"
    else:
        vf = ("[0:v]split[b][f];[b]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
              "boxblur=12:2,eq=brightness=-0.12,scale=1080:1920[bg];[f]scale=1080:-2[fg];"
              "[bg][fg]overlay=0:(H-h)/2,setsar=1[v]")
    ff("-i", a.src, "-filter_complex", vf, "-map", "[v]", "-map", "0:a?", *X264, *AAC, *FAST, a.out)


def c_jumpcut(a):
    p = need_audio(a.src)
    keep, t = [], 0.0
    for s, e in pauses(a.src, max(a.longer, 0.1)):
        if e - s <= a.keep:
            continue
        if s + a.keep / 2 > t:
            keep.append((t, s + a.keep / 2))
        t = e - a.keep / 2
    if p["dur"] - t > 0.05:
        keep.append((t, p["dur"]))
    fc = "".join(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                 f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (s, e) in enumerate(keep))
    fc += "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]"
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as fh:      # long classes overflow the command line
        fh.write(fc)
        fh.flush()
        ff("-i", a.src, "-filter_complex_script", fh.name, "-map", "[v]", "-map", "[a]", *X264, *AAC, *FAST, a.out)
    print(f"{len(keep)} parts kept, {p['dur']:.1f}s -> {sum(e - s for s, e in keep):.1f}s")


def c_speed(a):
    p = need_audio(a.src)
    if not 0.5 <= a.factor <= 2:
        sys.exit("speed must be between 0.5 and 2")
    ff("-i", a.src, "-filter_complex", f"[0:v]setpts=PTS/{a.factor},fps={p['rate']}[v];[0:a]atempo={a.factor}[a]",
       "-map", "[v]", "-map", "[a]", *X264, *AAC, *FAST, a.out)


def c_srt(a):
    def ts(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    groups = []
    for s, e, w in json.load(open(a.words)):
        g = groups[-1] if groups else None
        if g and s - g[1] < 0.5 and len(g[2]) + len(w) < a.chars and not re.search(r"[।?!]$", g[2]):
            g[1], g[2] = e, f"{g[2]} {w}"
        else:
            groups.append([s, e, w])
    with open(a.out, "w", encoding="utf-8") as fh:
        for i, (s, e, t) in enumerate(groups, 1):
            fh.write(f"{i}\n{ts(s)} --> {ts(e)}\n{t}\n\n")
    print(f"{len(groups)} subtitles (wording is phonetic: correct it by meaning before burning)")


def c_burn(a):
    from fontTools.ttLib import TTFont
    path = os.path.join(FONTS, a.font)
    if not os.path.exists(path):
        sys.exit(f"no such font: {path}")
    name = TTFont(path)["name"].getDebugName(4)
    style = (f"Fontname={name},Fontsize={a.size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
             "BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=24")
    ff("-i", a.src, "-vf", f"subtitles=filename='{esc(a.subs)}':fontsdir='{esc(FONTS)}':force_style='{style}'",
       "-map", "0:v", "-map", "0:a?", *X264, "-c:a", "copy", *FAST, a.out)


def c_clean(a):
    need_audio(a.src)
    ff("-i", a.src, "-map", "0:v", "-map", "0:a", "-af",
       f"highpass=f=80,afftdn=nr=12:nf=-45,loudnorm=I={a.lufs}:TP=-1.5:LRA=9,aresample=48000",
       "-c:v", "copy", *AAC, *FAST, a.out)


def c_music(a):
    d = need_audio(a.src)["dur"]
    ff("-i", a.src, "-stream_loop", "-1", "-i", a.music, "-filter_complex",
       "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit[v1][v2];"
       f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.db}dB,"
       f"afade=t=in:d=0.8,afade=t=out:st={max(0, d - 2):.2f}:d=2[m];"
       "[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck];"
       "[v1][duck]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false[a]",
       "-map", "0:v", "-map", "[a]", "-c:v", "copy", *AAC, "-t", f"{d:.3f}", *FAST, a.out)


def c_compress(a):
    p = probe(a.src)
    total = a.mb * 8 * 1024 * 1024 * 0.96 / p["dur"] / 1000          # kbit/s
    audio = 96 if total > 500 else 48
    video = total - audio
    if video < 80:
        sys.exit(f"{a.mb} MB is too small for {p['dur']:.0f}s of video")
    h = next(h for h, least in ((1080, 2200), (720, 900), (480, 350), (360, 0)) if video >= least)
    # h is the short side, so vertical videos are not shrunk to a tiny width
    vf = f"scale=-2:'min(ih,{h})'" if p["w"] >= p["h"] else f"scale='min(iw,{h})':-2"
    with tempfile.TemporaryDirectory() as tmp:
        common = ["-i", a.src, "-map", "0:v", "-vf", vf, "-c:v", "libx264", "-preset", "medium",
                  "-b:v", f"{video:.0f}k", "-pix_fmt", "yuv420p", "-passlogfile", os.path.join(tmp, "p")]
        ff(*common, "-pass", 1, "-an", "-f", "null", os.devnull)
        ff(*common, "-pass", 2, "-map", "0:a?", "-c:a", "aac", "-b:a", f"{audio}k", *FAST, a.out)
    print(f"{os.path.getsize(a.out) / 1048576:.2f} MB")


def c_frame(a):
    if a.at >= probe(a.src)["dur"]:
        sys.exit("--at is past the end of the video")
    ff("-ss", a.at, "-i", a.src, "-frames:v", 1, a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")

    def cmd(name, fn, *pos):
        s = sub.add_parser(name)
        for x in pos:
            s.add_argument(x)
        s.set_defaults(fn=fn)
        return s
    cmd("probe", c_probe, "src")
    cmd("pauses", c_pauses, "src").add_argument("--near", type=float)
    s = cmd("cut", c_cut, "src", "out")
    s.add_argument("--start", type=float, default=0.0)
    s.add_argument("--end", type=float)
    s.add_argument("--snap", type=float, default=0.0, help="move each end to the nearest pause within N seconds")
    cmd("join", c_join, "out").add_argument("clips", nargs="+")
    s = cmd("vertical", c_vertical, "src", "out")
    s.add_argument("--mode", choices=["blur", "crop"], default="blur")
    s.add_argument("--x", type=float, default=0.5, help="crop position, 0 = left, 1 = right")
    s = cmd("jumpcut", c_jumpcut, "src", "out")
    s.add_argument("--longer", type=float, default=0.6)
    s.add_argument("--keep", type=float, default=0.2)
    cmd("speed", c_speed, "src", "out").add_argument("factor", type=float)
    cmd("srt", c_srt, "words", "out").add_argument("--chars", type=int, default=38)
    s = cmd("burn", c_burn, "src", "subs", "out")
    s.add_argument("--font", default="NotoSansBengali-Black.ttf")
    s.add_argument("--size", type=int, default=20)
    cmd("clean", c_clean, "src", "out").add_argument("--lufs", type=float, default=-14)
    cmd("music", c_music, "src", "music", "out").add_argument("--db", type=float, default=-20)
    cmd("compress", c_compress, "src", "out").add_argument("--mb", type=float, default=6.5)
    cmd("frame", c_frame, "src", "out").add_argument("--at", type=float, default=0.0)
    a = ap.parse_args()
    try:
        a.fn(a)
    except subprocess.CalledProcessError as e:
        sys.exit(f"ffmpeg failed (exit {e.returncode})")


if __name__ == "__main__":
    main()
