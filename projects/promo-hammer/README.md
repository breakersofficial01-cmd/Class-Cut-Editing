# Promo 03: hammer (metal-folding clip)
Hook (3.4 s, raw, no added text or sound): frames 0-69 (zigzag metal folds shut) + 706-737 (last hammer blows) of the clip.
The music drops on the final blow and a drawn hammer knocks every title flush; the 14 class tiles hinge up like the metal.
Source clip carries 5-Minute Crafts / Craft Hacks Studio marks: left visible on purpose.

    ffmpeg -i clip.mp4 -vf "select='between(n,0,69)+between(n,706,737)',scale=1080:1920:flags=lanczos,unsharp=5:5:0.4" -fps_mode vfr -q:v 2 build/fr/%03d.jpg
    node engine/promo/render.js build silent.mp4 3        # build/ = index.html, logo.png, CC Anek fonts, fr/
    python3 projects/promo-hammer/sound.py clip.mp4 mix.wav   # Brazilian-funk bounce, 150 bpm; then gain to -13 LUFS and mux
