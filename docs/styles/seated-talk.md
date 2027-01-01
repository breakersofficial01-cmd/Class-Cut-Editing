# Seated talks (owner on a chair, speaking to camera)

**Status: first proposal, Jan 2027. The owner has not yet sent a seated video or approved a sample.** The owner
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
