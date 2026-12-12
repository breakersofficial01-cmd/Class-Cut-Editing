# Reference 02: "lavender kinetic" captions (decoded 2026-12-12)

Source: 15 s owner-supplied clip, 1280x720, 30 fps, 44.1 kHz. A Bangla physics class (wave speed / medium /
frequency), teacher standing at a dark set, question slide in a purple box across the top. The channel
watermarks belong to another brand: **never copy their logos, names or slide frame**, only the editing ideas.

> Status: **learning only, not approved house style.** `docs/STYLE_GUIDE.md` (white text + yellow accent)
> still wins. This look breaks two hard rules (purple fill, red/orange leak). Use it only if the owner
> asks for "the lavender style" or for a test. The ideas that fit our house style are listed at the end.

## 1. Caption layout
- **Position: mid-left, in the empty dark space beside the teacher** (x ~ 2-35 % of width, y ~ 45-65 %),
  not the lower third. Text never covers the face or the slide box.
- **Three-tier stack**, tight leading (lines touch or overlap slightly):
  1. small lead-in line on top (e.g. "যদি", "এইটা কিন্তু", "যতক্ষণ"), white, about 0.45x the big size,
     left-aligned to the big word, sometimes indented
  2. **one big keyword** (e.g. "মাধ্যম", "Frequency", "এই ম্যাথ"), about 100-110 px tall at 720p
  3. small tail line below, **right-aligned to the end of the big word** ("চেঞ্জ হয়", "পারবে না", "একই")
- Some beats use one line only ("তরঙ্গবেগ", "বেগ একই").
- **Final beat moves to the bottom-center** as one wide sentence (~60 px): "মাধ্যম চেঞ্জ তো বেগ চেঞ্জ",
  keywords in the gradient and joining words in white. That is the summary line.
- When a new group arrives the previous one either clears first or shifts up a line (Frequency moved up
  to make room for "এইটা কিন্তু").

## 2. Type
- Bangla: **heavy bold italic**, rounded display face. It looks like **Li Ador Noirrit Bold Italic** (the
  family we already license), with lead-in/tail lines in the same Bold Italic at a smaller size. No ExtraLight is used.
- English words: a **geometric sans, ExtraBold/Black Italic** (looks like Poppins or Montserrat ExtraBold Italic).
  Keep English words in a Latin font, not the Bangla font.
- **Flat 2D only**: no 3D extrusion, no outline, no glow. Just a very soft, low-opacity dark drop shadow
  (~4 px blur, offset 2 px down) for separation from the dark background.

## 3. Color (measured from pixels)
| Element | Color |
|---|---|
| Big keyword | **vertical gradient**, top `#A086FE` (lavender-violet) to bottom `#ECBDFC` (pale pink-lilac) |
| Lead-in / tail lines | white `#FFFFFF` |
| Bottom summary line | keywords in the gradient, joining words in white |

The purple matches the slide-box border, so the captions feel like part of the class set.

## 4. Text animation (the main reason this feels premium)
Each line has its own entrance, staggered ~0.25 s, so one caption builds in 3 steps:
- **Typewriter-spread**: glyphs appear one by one, first spaced wide ("য ত ক্ষ ণ", "ত র"), then snap
  together into the word over ~0.25 s. Used on the big keyword and on lead-ins.
- **Blur-in**: the line starts heavily Gaussian-blurred and slightly transparent, then sharpens in
  ~0.25 s. Used on almost every tail line ("চেঞ্জ হয়", "f চেঞ্জ হবে").
- **Slide-in from left with motion blur**: the line enters from off-frame left ("যদি উৎস", "বেগ একই"),
  about 0.2 s, ease-out.
- **Exit**: hard cut, or a quick blur-out, about 0.15 s. No bounce, overshoot or emoji.
- Captions follow the speech word by word: the big word lands on the spoken word.

## 5. Picture and transitions
- Framing is **mostly static** (wide 1.0x). Only the very first frame is punched in (~1.3x) and cuts to
  wide at ~0.2 s, as a hook jolt. No jump-zoom rhythm.
- **One light leak** at the idea change (~10.7 s), ~0.35 s: red-orange wash, then a white flash peak,
  then a red film burn sweeping across, then clean. Strong and warm, not our soft yellow sparkle.
- **Ends with a ~0.4 s fade to black.** (Don't copy this for our intros: the owner appends the long video, and
  a fade would show at the join.)
- No banners, stickers, emojis, "?!" or progress bars, the same as our rules.

## 6. Pacing
- 15 s, 7 caption groups, so a new text event every ~0.5 s and a new group every ~2 s. Denser than our
  5-6 captions per 20 s. Text is on screen ~90 % of the time.
- Beat order: condition ("যদি মাধ্যম চেঞ্জ হয়") -> consequence ("তরঙ্গবেগ চেঞ্জ হবে") -> second condition
  ("যদি উৎস চেঞ্জ হয়") -> consequence ("Frequency f চেঞ্জ হবে") -> warning ("এইটা কিন্তু মাথায় রাখতে হবে",
  "এইটা যে ভুলে যাবে এই ম্যাথ পারবে না") -> [leak] -> rule ("যতক্ষণ মাধ্যম একই, বেগ একই") -> one-line summary.
  It is a mini-lesson in the hook: the viewer learns the rule *and* is warned they'll fail without it.

## What to borrow for our house style (no rule broken)
1. **Three-tier stack with a right-aligned tail** and the big keyword in the middle.
2. **Blur-in** for setup/tail lines and the **typewriter-spread** entrance for the punch word, as alternatives to our wipe/slide-up.
3. **Mid-left placement in empty space** when the teacher stands right of frame (a per-caption `pos` override).
4. **The warning beat** ("এটা না জানলে এই অঙ্ক পারবে না") is a strong retention hook for MCQ Booster.
5. **A bottom summary line** as the last caption, ending ≥3 s before the join.
6. **English terms in a Latin geometric italic** instead of rendering them with the Bangla font.
7. A denser caption rhythm (a group every ~2 s) for fast-talking segments.

Machine-readable values: `engine/style/presets/lavender_kinetic.json`. The renderer can't draw gradient fills or
the blur/typewriter entrances yet. Add them to `engine/youtube_intro.py` before using this preset.
