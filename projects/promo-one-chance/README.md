# Promo 01: "সুযোগ একটাই" (one chance)

Hook: "You Have ONE Chance" car clip, only 0.0-3.4 s. The car's dark underside fills the lens at 3.4 s, so the cut
to the dark graphics is hidden. Output 1080x1920, 30 fps, 20.4 s, last frame = first frame (loops).

| Time | Beat | Voice line (if a voice is added) |
|---|---|---|
| 0.0 | Raw hook clip, no text or added sound | (none, let the clip play) |
| 3.4 | মিস করলে? / replay card | মিস করলে? গেমে আবার খেলা যায়। |
| 5.9 | MCQ-তে যায় না। | কিন্তু MCQ-তে যায় না! |
| 7.4 | Playable MCQ with 3-2-1 | স্বরযন্ত্রের ইংরেজি কোনটা? তিন সেকেন্ড! |
| 11.4 | Larynx fills | Larynx! গুলিয়ে ফেললেই এক নম্বর শেষ। |
| 13.4 | 25 bubbles | পঁচিশটা MCQ, প্রতিটায় সুযোগ একটাই। |
| 15.4 | MCQ BOOSTER locks into its outline | MCQ Booster! এক অধ্যায়ের MCQ, এক ক্লাসে। |
| 17.9 | YouTube search bar | ইউটিউবে সার্চ করো, Breaking School। |

Build folder needs: index.html, logo.png (Drive `1cSawj6uP476IcgLLhPbEoWdjQaAO9sB1`), CCAnekBlack.ttf, CCAnekSemi.ttf and `fr/001.jpg...`:

    ffmpeg -i clip.mp4 -vf "crop=720:1124:0:78,scale=-2:1920:flags=lanczos,crop=1080:1920,unsharp=5:5:0.5" -q:v 3 fr/%03d.jpg
    node engine/promo/render.js <build> silent.mp4 3
    python3 projects/promo-one-chance/sound.py clip.mp4 snd.wav [voice.wav]
    ffmpeg -i silent.mp4 -i snd.wav -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k out.mp4
