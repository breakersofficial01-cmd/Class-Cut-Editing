# Breaking School style library

The owner keeps reference edits in Google Drive folder
`1WH-s8LMHmsmnbZjiQ9_ejfgYp57HWM2S` ("reference videos"). Each one has been studied and written down here
as a named style. **Never edit randomly: every clip uses exactly one of these styles.**

| Style | Name | Drive file | Feel | Best for |
|---|---|---|---|---|
| A | Violet Glide | `Style A` (1E7TVrM7…) | Calm, premium, lavender-violet italic words floating beside the teacher on a dark set | Concept explanations, cause→effect rules, physics/biology theory |
| House | Gold 3D Intro | (earlier reference, not in this folder) | Polished, white 3D text + yellow glow | 16:9 YouTube intros (the owner's approved default). Full spec: `docs/STYLE_GUIDE.md` |
| B | Neon Story | `VID_20261213_051713.mp4` | Motivational, cinematic, metaphor cut-aways | "Why this matters", study motivation, big-idea openers |
| C | Kinetic Stack | `VID_20261213_051757.mp4` | Loud, punchy, stacked word-by-word type + stickers | MCQ tricks, traps, numbers, "don't make this mistake" |
| D | Magenta Mind | `VID_20261213_051824.mp4` | Storytelling, illustrated brain metaphors, pink glow | Concept confusion, "think about it", grammar/logic |
| E | Center Pop | `VID_20261213_051856.mp4` | Clean, minimal, text-only centre pops on a dark board | Formula/relationship explanations, written-problem solving |
| F | Promo Hype | `VID_20261213_051654.mp4` | Sales energy: huge gold 3D headline, subject tag boxes, screen recording | Course/offer promos, "everything in one class" clips (not plain teaching) |
| G | Neon Motion | `VID_20261213_051937.mp4` | Multi-colour neon captions + typewriter line + animated diagram/graph scene | Maths-heavy physics, vectors, graphs, anything better *shown* than said |
| H | Announcement | `VID_20261213_052042.mp4` | Branded blue intro card, picture-in-picture, bold italic headline + icon | Announcements, exams, offers, results (talk-to-camera, no board) |
| I | Formula Blue | `VID_20261213_052904.mp4` | Floating maths-formula overlay, heavy blue italic punch word, light-leak | Calculation MCQs ("হিসাব-নিকাশ করতে হবে"), numerical problems |

All 9 references studied (Dec 2026). Full specs: `catalog.md`. Contact sheets: `frames/`. If the owner adds
a new reference, study it, add a spec to `catalog.md` and a row above (or note it as a variant).

## Shared rules (all styles)
- Source footage: Breaking School board classes, 16:9, teacher + slide/board. Keep the voice untouched
  (no speed change, no re-timing, peak limiter only).
- Captions are **Bangla, spoken-style, rewritten by meaning** (never copy garbled transcript words).
  English subject words stay English (MCQ, knowledge, science, constant). "Hard" instead of হঠাৎ.
- Captions appear **word by word / phrase by phrase in sync with the voice**, timed from transcript word
  timestamps. Key word = biggest or coloured.
- Heaviest editing is in the **first 15-20 s** (the hook). After that the edit relaxes: fewer captions,
  footage runs clean, so the viewer settles into the explanation.
- When a new MCQ/slide appears, leave it readable (no caption covering the question) for ~2-3 s.
- No top/bottom banners, CTAs, progress bars or answer reveals.

## How to choose a style for a clip
1. Read the clip's transcript and decide what kind of moment it is:
   - motivational / "why learn this" → **B**
   - MCQ with a trap, numbers, units, a common mistake → **C**
   - a confusion or "two things look the same" idea, logic, grammar → **D**
   - formula, proportionality, solving a written problem step by step → **E**
   - a rule or concept explained calmly to camera → **A**
   - vectors, graphs, fields, something a diagram animation explains → **G**
   - a numerical/calculation MCQ → **I**
   - promo of a course or class → **F**; announcement/exam/offer → **H** (only for those kinds of clips)
   - a clean 16:9 YouTube intro → **House** (`docs/STYLE_GUIDE.md`)
2. **Rotation rule:** in one batch, never use the same style on two clips in a row, and spread styles so
   no style is used more than twice as often as any other. If the best fit was just used, take the
   second-best fit.
3. Record the choice in `projects/<slug>/clips.md` (clip, time range, style, one-line reason) and list it
   in the Drive delivery note so the owner can compare performance per style.
4. If the owner later says a style performs best, raise its weight here.

## Always, in every style
- Dark contrast on the top and bottom of the frame (gradient to clear). `engine/clips.py` does it by default; see CLAUDE.md.
