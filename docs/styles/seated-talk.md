# Seated talks (owner on a chair, speaking to camera)

**Status: researched and made once, Jan 2027; the owner has not approved it yet.** The owner
said only that these must not be edited like the standing board classes, and that the edit must come from
**`docs/RESEARCH_FIRST.md`**. What is below is a fallback; research findings replace it.

**How to recognise it:** the owner is sitting and giving a speech. There is usually no board, slide or MCQ.
Decide the format from `analyze.py`'s contact sheet before choosing any style.

**What changes:** in a board class the board holds attention. Here only the face, voice and words do, so the
edit supports the message and stays calmer than a class clip.

| | Standing board class | Seated talk |
|---|---|---|
| Hook | First seconds of the class | Strongest line of the speech, tight on the face |
| Zoom | Board word, MCQ, teacher | Face only: slow push-in on a point, back to wide on a new idea |
| Captions | Around the board and options | Through the whole talk, lower third, clear of face and hands; key words big |
| Visuals | Board carries it | B-roll or a motion card (`motion/`) for an example, number or list |
| Effects | Leaks, stickers, pops | Few: a leak only on a topic change, stickers rare, soft sounds |
| Music | None | Optional low bed under the voice (`toolbox.py music`), owner's track |

**Pacing:** remove only dead air, false starts and repeats. Keep pauses that carry emotion. Hide each cut with
a zoom change or B-roll. Show the owner the first result, since class edits never change timing.

**Look by purpose** (specs in `catalog.md`)
- Motivation, story, life advice → B (Neon Story)
- Calm advice, study tips, explaining an idea → A (Violet Glide)
- Exam, result, course or offer news → H (Announcement)
- Do not use C, E, G or I: they are built around a board, MCQ or formula.

One look for the whole video. `clips.py` renders the A and B captions; H and B-roll need `motion/` or sourced
footage. `clips.py` edits heavily only for `hook` seconds, so set `hook` to the full length for these.

## First one made: `projects/ssc-practice-talk/` (Jan 2027, version 1, not yet approved)
Render: `python3 engine/talk.py projects/ssc-practice-talk/talk.json <source> <out>` (`--still 1.5,20` for quick checks).
- Made before the online research, at the owner's request. Research should still improve it.
- Look: white + yellow captions with a dark outline under the chin, red only for warnings, face zooms, numbered
  steps panel, exam-paper cut-away, end card.
- Word timing: whisper large-v3 stalled on this recording. Aligning the owner's own transcript to the audio in
  pieces of 10 s or less worked. Check each join for leftover syllables of the removed sentence.
- Phone recordings can be very quiet (-33.6 LUFS here): `talk.py` raises the voice to about -14.

## Research, 1 Jan 2027: 5 exam-advice Shorts (studied on the owner's Mac)
Views against the median of that creator's 48 listed Shorts. Older videos are compared with current uploads, so
ratios are rough. Frames and transcripts only: nobody listened to the sound. Correlation, not proof.

| Short | Views / typical | Editing |
|---|---|---|
| `8je2-PtU-zY` Ultimate Ivy League Guide (English, 51 s) | 1.73M / 33K | Cut every ~3 s, captions of 1-4 words 69% down, marked paper at 0.5 s, real study footage, one request |
| `zfHhkL5f0y4` Nandini Sharma (Hindi, 40 s) | 4.03M / 16K | No visible cuts or captions, fixed title, free PDF for a comment |
| `5nb-DChz_ww` AlorTarikh2.0 (Bangla, 48 s) | 3.34M / 178K | Insert every ~2 s, keyword captions; its film clips are likely copyrighted, do not copy |
| `E7ruGNcXG_g` Bong Mistry (Bangla, 60 s, 2025) | 867K / 20K | One take, written list, countdown 4 to 1 |
| `VMwvpRzgps4` Rojgar with Ankit (Hindi, 52 s, 2025) | 1.65M / 274K | Same message as ours; two reframes, no captions |

**Use:** open on the specific mistake, no greeting; face large; real numbers on screen; mistake first, then one
doable action; few words; 3-4 short inserts; one request at the end; 50-60 s. Do not over-edit: three of the five
are nearly unbroken takes.

**Version 2** (`talk_v2.json`) applies this: opens on "অনেকে জাস্ট মার্ক দেখে", inserts for the marked paper, practice
calendar and wrong MCQ answer, shorter captions, about 58 s.

## Second talk: study distraction (2 Jan 2027, version 1, not yet approved)
Spec: `projects/study-distraction-talk/talk.json`. Same style as version 2 above, plus:
- `auto_grade` (face box) for backlit, hazy phone footage or a walk between rooms: it removes haze and keeps the face evenly lit.
- New cards: `notifs` (alerts piling up; good cover for a look-away), `routine`, `timer`, `lock`. Use invented, generic app
  alerts, never real app logos.
- When the talker sits low in frame, put captions at `caption_y` about 1440 so they stay off the beard.
- YouTube's own transcript with its second marks is good enough to align word times; fix its spelling by hand.

## Caption style for talks: "promo" (owner's choice, 2 Jan 2027)
The owner rejected the heavy black outline with yellow and red key words, and asked for the text of the MCQ Booster phonk promos
("aura farming" videos, `projects/promo-*` on branch `claude/busy-darwin-qg9nwk`). Set `"caption_style": "promo"`:
Anek Bangla Black, white, **no outline**, soft shadow over a darkened lower third; `*key*` in amber #FFB11F; `!key!` in dark text on an
amber box, tilted 3 degrees, stamping in on the word; plain lines rise; end card on the promo's dark background with light streaks.
One box per caption at most, kept for the word that matters. No red.

## Caption style "glitch" (owner's request for the timer talk, 2 Jan 2027, not yet approved)
Copied from the owner's own Short `6F3_KkYz9u4` ("পরীক্ষায় কোন চিত্র আঁকবা?"), as measured by the Mac session. Set
`"caption_style": "glitch"`; spec: `projects/study-timer-talk/talk.json`.
- Anek Bangla Bold slanted 11 degrees (stand-in: the original's font is unknown, ask the owner), Poppins Black for English.
- 1-3 words a line, each line fitted to 85% of the width. Set-up line white #FBFDFB, punch line orange #FFB11F; the whole line changes colour.
- Enters at full size with 5 frames of red/green/blue split and sliding slices, then holds still, then cuts out. Line 2 glitches in on its word.
- A leading `~` adds two hollow echoes below: 3 or 4 key lines per video only.
- No outline, box or glow; the lower body fades to black. Keep the face high (`anchor` y = 1.0, zoom at least 1.15) so text clears the beard.
- Render came out 2 dB loud with this style's sounds: check loudness and bring it to about -14 LUFS.
