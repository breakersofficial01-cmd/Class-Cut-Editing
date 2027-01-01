# Class-Cut Editing (Breaking School)

Video editing engine for **Breaking School**, a Bangladeshi edtech brand (MCQ Booster series, Bangla-medium
science and maths classes). The owner posts on YouTube, Instagram, Facebook and TikTok and wants content that
gets views and shares and drives course sales. Claude acts as the editor and runs this pipeline on its own.

## Default task
When the owner sends a class video or Drive link and says something like "edit the first 20 seconds" or
"make this engaging", use the **`youtube-intro` skill** (`.claude/skills/youtube-intro/SKILL.md`) and
follow `docs/STYLE_GUIDE.md` exactly. The goal is one render that is right first time. Don't re-ask
style questions: they were settled with the owner and are written down there.

## First check: what kind of video is it?
Not every video is edited the same way (owner's instruction, Jan 2027).
- **MCQ / board class clips** → the reference styles and workflow below.
- **Anything new** (sitting on a chair giving a speech, vlog, promo, other) → follow `docs/RESEARCH_FIRST.md`:
  watch the owner's video, find the best-performing videos of that kind online, and apply the best editing.
  Do not force a class style onto it. Seated-talk starting notes: `docs/styles/seated-talk.md`.

## Clips from long lectures (Reels/Shorts) — style library
When cutting several clips from a long class, never edit randomly: pick one style per clip from
**`docs/styles/README.md`** (styles A–I plus the House gold-3D intro, studied from the owner's 9
reference edits in Drive; specs in `docs/styles/catalog.md`, House = `docs/STYLE_GUIDE.md`). Choose the style that fits the clip's moment
and rotate so consecutive clips never share a style.

### The clips workflow (agreed with the owner, Dec 2026)
1. Owner sends: the long class (YouTube link, or better a Drive link shared "anyone with the link"),
   its **Bangla transcript** (ideally .srt with timestamps), and a Drive folder for the results.
2. Read the transcript and pick segments where one topic or MCQ is explained **completely** (clear
   start, clean ending, no mid-sentence cuts). Length follows the explanation: usually 1-5 min.
3. For the first few batches, send the owner the list (time range, topic, hook line, chosen style)
   for approval before cutting. Once the owner trusts the picks, go straight to rendering.
4. Cut, then edit each clip in its chosen style (`docs/styles/`), using the owner's transcript for
   exact caption wording.
5. Upload finished clips to the owner's Drive folder with a delivery note: clip, time range, style,
   and ready-to-post captions/hashtags per platform (Instagram, YouTube Shorts, Facebook, TikTok).
- Reference videos live in Drive folder `1WH-s8LMHmsmnbZjiQ9_ejfgYp57HWM2S` (download with
  `engine/fetch.sh <file-id>`; the Drive connector can't download files over 10 MB).
- Format: the owner chose **16:9** (first batch, Dec 2026).
- Render with `python3 engine/clips.py <spec.json> <source.mp4> <out.mp4>`; worked example with all
  12 specs: `projects/gas-transport-ch7/`.
- Source video: YouTube blocks downloads from the cloud ("confirm you're not a bot"). Either the owner
  uploads the class to Drive ("anyone with the link"), or the owner's assistant **Muse** cuts the ranges
  (with 2 s padding each side, exact names) into the output Drive folder. Then snap each start/end to the
  nearest pause with silencedetect and shift caption times by the same offset.
- Frame layouts: **PDF pages** (teacher left) → captions bottom-centre, x≈0.58, y≈0.9. **MCQ slides**
  (question top, 4 options, teacher right, ticker at the bottom) → one-line captions in the band between
  option ঘ and the ticker (`look: {x:0.42, y:0.955, stack:false, inline_mix:true, size:84, small:60}`),
  stickers in the header gap (~[1490,80]), zoom ≤1.08. Never cover the question or options.
- Delivery: the Drive connector uploads only files under ~7 MB, so finished clips go to the owner with
  SendUserFile; the delivery note (captions/hashtags per platform) goes in Drive as a Google Doc.

## Key rules (details in docs/STYLE_GUIDE.md)
- YouTube 16:9, same resolution, fps, length, speed and voice level as the source. The owner appends the
  rest of the long video after it.
- No top or bottom banners, CTAs or answer reveals. Captions sit in the lower third.
- Li Ador Noirrit (Bold Italic / Italic / ExtraLight Italic) **white 3D text with yellow glow**. Yellow is
  the only accent color.
- Write "Hard" instead of হঠাৎ.

## Toolkit
`docs/TOOLKIT.md` lists every tool, which job it is for, and what is deliberately not in the repo. For edits
outside the house styles (cut, join, 9:16, subtitles, music, compress...) use `engine/toolbox.py`. For styles F
and H and for title cards use `motion/`. After changing anything in `engine/`, run `python3 engine/selftest.py`.

## Layout
- `engine/youtube_intro.py`: the renderer (zooms, light leaks, stickers, 3D captions, SFX kit, mix).
- `engine/style/house_style.json`: approved style values (fonts, sizes, glow, SFX level).
- `engine/setup.sh`, `fetch.sh`, `transcribe.py`, `analyze.py`: session setup (runs by itself at session
  start), Drive download and folder listing, Bangla transcript, clip analysis.
- `engine/toolbox.py`, `selftest.py`: general edits, and a check that every tool works.
- `motion/`: HTML + GSAP motion graphics rendered to MP4. `vendor/skills/`: MIT-licensed reference skills.
- `projects/<slug>/youtube.json`: per-video content (zooms, leaks, captions). The gold example is
  `projects/tarunasthi-mcq11/`.
- `engine/render.py`, `overlays.py`, `build.sh`: older 9:16 shorts pipeline (rejected for YouTube intros;
  keep it only for Reels/TikTok if asked).

## Environment notes
- Network hosts needed (already allowed on the owner's Default cloud environment): drive.google.com,
  drive.usercontent.google.com, huggingface.co, us.aws.cdn.hf.co (+ package registries).
- Li Ador Noirrit fonts are licensed (Lipighor) and **git-ignored**. If `engine/fonts/LiAdorNoirrit-*.ttf`
  are missing, ask the owner to upload them
  (the owner re-uploads them every session by choice; `engine/setup.sh` auto-installs uploads).
- **This repo is public.** Never commit videos, audio, licensed fonts, student data or keys (the open-licence
  fonts in `engine/` are fine). Work in the scratchpad and deliver with SendUserFile.
