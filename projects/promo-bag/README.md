# Promo 04: school bag (late-student classroom skit)
Hook (3.4 s, raw): frames 0-62 (bag thrown through the window lands on the teacher's desk) + 210-248 (push-in on the late boy).
The skit's film-clip reaction ending is not used. After the drop a drawn Breaking School bag throws out every title, then flies
back out of the window into frame 0 for the loop. The bag fills the bottom 400 px, which stays free of text.

    ffmpeg -i clip.mp4 -vf "select='between(n,0,62)+between(n,210,248)',scale=1080:1920:flags=lanczos,unsharp=5:5:0.4" -fps_mode vfr -q:v 2 build/fr/%03d.jpg
    node engine/promo/render.js build silent.mp4 4        # build/ = index.html, logo.png, CC Anek fonts, fr/
    python3 projects/promo-bag/sound.py clip.mp4 mix.wav  # funk beat in D minor + school bell; then gain to -13 LUFS and mux
