"""Make a 15-second vertical lookbook from the latest three numbered Sadali portraits."""
from pathlib import Path
import math
import subprocess
import tempfile
import wave
from array import array

OUT = Path("sadali-lookbook.mp4")
RATE = 24000


def soundtrack(path):
    notes = (62, 66, 69, 73, 71, 69, 66, 64)
    samples = array("h")
    for i in range(15 * RATE):
        t = i / RATE
        beat = int(t * 1.6)
        age = t - beat / 1.6
        frequency = 440 * 2 ** ((notes[beat % len(notes)] - 69) / 12)
        phase = 2 * math.pi * frequency * age
        envelope = min(age * 55, 1) * math.exp(-4.5 * age)
        note = (math.sin(phase) + 0.22 * math.sin(2 * phase)) * envelope
        samples.append(round(4500 * note * min(1, (15 - t) / 0.7)))
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())


def render():
    photos = sorted(Path("assets/photos").glob("sadali_*.jpg"),
                    key=lambda p: int(p.stem.split("_")[-1]))[-3:]
    if len(photos) != 3:
        raise ValueError("Three numbered portraits are required")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        for index, photo in enumerate(photos):
            title = ("The floral edit", "Garden notes", "In bloom")[index]
            filters = (
                "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
                "zoompan=z='1.0+on*0.00065':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=120:s=1080x1920:fps=24,"
                "drawbox=x=0:y=1580:w=iw:h=340:color=0x241c20@0.84:t=fill,"
                "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
                "text='S A D A L I    /    F A S H I O N':fontsize=29:fontcolor=0xf5ddd2:x=72:y=1640,"
                "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf:"
                f"text='{title}':fontsize=79:fontcolor=white:x=68:y=1706,"
                "fade=t=in:d=0.25,fade=t=out:st=4.75:d=0.25"
            )
            subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(photo), "-vf", filters,
                            "-frames:v", "120", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "22", "-pix_fmt", "yuv420p", str(folder / f"{index}.mp4")], check=True)
        playlist = folder / "clips.txt"
        playlist.write_text("".join(f"file '{i}.mp4'\n" for i in range(3)))
        music = folder / "music.wav"
        soundtrack(music)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(playlist), "-i", str(music), "-c:v", "copy", "-c:a", "aac",
                        "-movflags", "+faststart", str(OUT)], check=True)


if __name__ == "__main__":
    render()
