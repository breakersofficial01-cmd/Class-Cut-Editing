---
name: youtube-intro
description: Edit the first ~20 seconds of a Breaking School Bangla class video for YouTube in the approved house style (default since 2026-12-12 is the lavender kinetic look - gradient Li Ador keywords, typewriter/blur/slide entrances, warm light leak; classic white+yellow 3D only on request). Use when the user shares a video or Drive link and asks to edit / make engaging / "edit that 20 seconds" / make an intro.
---

# YouTube intro: one-shot workflow

Goal: render **once**, correctly, without asking the owner design questions. Every style decision is already
made in `docs/STYLE_GUIDE.md`. Read it fully before writing the config. Only ask the user something if a
step below is actually blocked (private link, missing fonts).

Work dir: `W=<scratchpad>/<slug>` (slug = short English name of the topic, e.g. `tarunasthi-mcq11`).

## 1. Setup (about 1 min)
```
bash engine/setup.sh
```
If it reports missing Li Ador fonts, ask the user to upload Li Ador Noirrit Bold Italic (all three .ttf files
only for the classic style) and copy them into `engine/fonts/` with the names it prints. Never substitute another font.

## 2. Get the video
```
bash engine/fetch.sh "<drive link or uploaded file path>" $W/src.mp4
```
If it fails with a sign-in page, ask for sharing set to "Anyone with the link can view".
If the clip is longer than ~25 s, cut the first 20-21 s at a sentence end only if the user asked for that.
Otherwise edit the whole clip they sent.

## 3. Understand the clip (run both, in parallel)
```
python3 -I engine/transcribe.py $W/src.mp4 $W/words.json      # Bangla word timestamps, ~5 min on CPU
python3 -I engine/analyze.py   $W/src.mp4 $W/an               # contact sheet, scene cuts, grid frames
```
Then **Read** `$W/an/contact.png` and the `grid_*.png` frames. Note:
- what is on screen when (board word, MCQ slide, teacher position, where the face is);
- slide changes from `report.json` `scene_cuts` (each gets a light leak + a ~3 s caption-free 1.0x hold);
- the meaning of each sentence (the transcript is phonetic; reconstruct the real Bangla).

## 4. Write `projects/<slug>/kinetic.json` (default style)
Copy the structure of `projects/_ref02-test/kinetic.json`. Style keys come from
`engine/style/presets/lavender_kinetic.json`; follow the DEFAULT section of `docs/STYLE_GUIDE.md`.
```
{"first_frame_punch": [1.3, 0.2, <face cx>, <face cy>],
 "leaks": [<t of the main idea change>],
 "groups": [
   {"end": 1.95, "lines": [                                   # pos "left" (default), x 40, big top y 320
      {"text": "যদি", "role": "lead", "at": 0.25, "dx": 70},
      {"text": "মাধ্যম", "role": "big", "at": 0.45},
      {"text": "চেঞ্জ হয়", "role": "tail", "at": 0.75}]},
   {"end": 3.9, "lines": [{"text": "যদি উৎস", "role": "big", "at": 2.75, "size": 90, "in": "slide_left"}, ...]},
   {"end": 14.0, "pos": "bottom", "lines": [{"text": "[g]মাধ্যম[/g] চেঞ্জ তো [g]বেগ[/g] চেঞ্জ", "role": "summary", "at": 12.6}]}],
 "sfx": [["sparkle", 0.3, 0.7]]}
```
- Coordinates are 1280x720 design px. Put the stack where the frame is empty: if the teacher is on the
  left, give the group `"x": 760` (or so). Never cover the face or the slide text.
- `at` = word timestamps from words.json (lead slightly before, big ON the keyword, tail on the result word).
- Group `end` = just before the next group's first `at` (≥0.1 s gap). Optional `"exit": "blur_out"`.
- Lines: `role` lead | big | tail | summary; optional `in` (typewriter | blur_in | slide_left),
  `size`, `dx`, `end`.

## 5. Render
```
python3 -I engine/kinetic_intro.py projects/<slug>/kinetic.json $W/src.mp4 $W/<Slug>_YouTube_Intro.mp4
```
(~10-40 s). Output matches the source size, fps, length and audio rate automatically.
(Classic style only on request: `projects/<slug>/youtube.json` + `engine/youtube_intro.py`, see the gold
example `projects/tarunasthi-mcq11/`.)

## 6. QC before sending (do not skip)
Extract one frame mid-way through every caption plus one at the end:
```
for t in <list>; do ffmpeg -v error -y -ss $t -i OUT.mp4 -frames:v 1 -vf scale=640:-1 $W/qc_$t.png; done
```
Tile them into one image with PIL and **Read** it. Check:
- Bangla conjuncts look right; no raw `{\...}` tag text visible; nothing cut off at the frame edges;
- lead / big / tail lines don't collide, the tail ends under the big word's end;
- no text over the face or the slide; long keywords not running into the teacher;
- big keyword in the lavender gradient, small lines white, English in Poppins;
- also grab one frame ~0.1 s after a typewriter / slide / blur start to see the motion;
- the last frame is unzoomed with no text (clean join).
Also run `ffmpeg -i OUT.mp4 -af ebur128=peak=true -f null -` and check the peak is at most -0.5 dBFS,
and that the duration matches the source to within 0.1 s.
Fix and re-render if anything fails. One extra QC loop is cheaper than a revision from the owner.

## 7. Deliver
- SendUserFile the MP4 (status normal) with a one-line caption.
- Short summary: the captions used (Bangla), where the zooms and leaks are, and anything uncertain in the
  transcript that the owner should double-check.
- Commit `projects/<slug>/kinetic.json` (never commit videos or the Li Ador fonts) and push to the
  session's branch.
