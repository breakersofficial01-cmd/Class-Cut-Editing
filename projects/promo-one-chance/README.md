# Promo 01: "সুযোগ একটাই" (one chance)

Hook: "You Have ONE Chance" car clip, only 0.0-3.4 s. The car's dark underside fills the lens at 3.4 s, so the cut
to the dark graphics is hidden. Output 1080x1920, 30 fps, 12.2 s, phonk at 150 BPM from 3.4 s, last frame = first frame (loops).

| Time | Beat | Voice line (if a voice is added) |
|---|---|---|
| 0.0 | Raw hook clip, no text or added sound | (none) |
| 3.4 | MCQ BOOSTER locks into its outline, "Level Up" | MCQ Booster! MCQ প্রস্তুতি Level Up করো। |
| 5.5 | ১৪টা ক্লাস FREE | চৌদ্দটা ক্লাস, একদম ফ্রি। |
| 7.25 | সাজেশন + দাগানো বই, এগুলোও FREE | সাজেশন আর দাগানো বই, এগুলোও ফ্রি। |
| 9.4 | YouTube search bar | ইউটিউবে সার্চ করো, Breaking School MCQ। |

Earlier 20 s version with a playable MCQ is in git history; the owner replaced it (goal: awareness, not teaching).

Build folder needs: index.html, logo.png (Drive `1cSawj6uP476IcgLLhPbEoWdjQaAO9sB1`), CCAnekBlack.ttf, CCAnekSemi.ttf and `fr/001.jpg...`:

    ffmpeg -i clip.mp4 -vf "crop=720:1124:0:78,scale=-2:1920:flags=lanczos,crop=1080:1920,unsharp=5:5:0.5" -q:v 3 fr/%03d.jpg
    node engine/promo/render.js <build> silent.mp4 3
    python3 projects/promo-one-chance/sound.py clip.mp4 snd.wav [voice.wav]
    ffmpeg -i silent.mp4 -i snd.wav -c:v copy -af volume=<-13 minus measured LUFS>dB,alimiter=limit=0.84:level=false -ar 48000 -c:a aac -b:a 192k out.mp4
