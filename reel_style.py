"""One-photo side-panel vertical Sadali reel with animated long Sinhala love messages."""
import io
import pathlib
import random
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/usr/share/fonts/truetype/noto/NotoSansSinhala-Regular.ttf"
def render(images, lines, out, seed):
    if len(images) != 1:
        raise ValueError("Sadali reel requires exactly ONE photo")
    folder = pathlib.Path(out).parent
    rng = random.Random(seed)
    photo = Image.open(io.BytesIO(images[0])).convert("RGB")
    w,h = 1080,1920
    bg = Image.new("RGB",(w,h),rng.choice([(37,20,55),(24,38,65),(54,26,51)]))
    # Image occupies the left-hand side; long text is on the right.
    pw = 430
    photo = photo.resize((pw,h),Image.Resampling.LANCZOS)
    bg.paste(photo,(0,0))
    overlay=Image.new("RGBA",(w,h),(0,0,0,0))
    od=ImageDraw.Draw(overlay)
    od.rectangle((pw-18,0,w,h),fill=(22,15,35,110))
    bg=Image.alpha_composite(bg.convert("RGBA"),overlay).convert("RGB")
    font=ImageFont.truetype(FONT,43)
    small=ImageFont.truetype(FONT,38)
    def wrap(draw,text):
        rows=[]; current=""
        for word in text.split():
            candidate=(current+" "+word).strip()
            if current and draw.textbbox((0,0),candidate,font=font)[2]>w-pw-105:
                rows.append(current);current=word
            else:current=candidate
        if current:rows.append(current)
        return rows
    chunks=[lines[0]+" "+lines[1],lines[2]] if len(lines)>=3 else [" ".join(lines)]
    clips=[]
    for idx,chunk in enumerate(chunks):
        frame=bg.copy()
        d=ImageDraw.Draw(frame)
        rows=wrap(d,chunk)
        step=76
        top=max(310,(h-len(rows)*step)//2)
        for j,row in enumerate(rows):
            d.text((pw+40,top+j*step),row,font=font,fill="#FFF3F6",stroke_width=1,stroke_fill="#37253A")
        d.text((pw+45,1650),"සඳලි",font=small,fill="#FFD4E3")
        framepath=folder/f"sadali-reel-{idx}.jpg"
        frame.save(framepath,quality=93)
        clip=folder/f"sadali-reel-{idx}.mp4"
        duration=9 if idx==0 else 7
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-i",str(framepath),"-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-vf",f"fade=t=in:st=0:d=0.6,fade=t=out:st={duration-0.6}:d=0.6,format=yuv420p","-t",str(duration),"-r","30","-c:v","libx264","-preset","veryfast","-c:a","aac","-shortest",str(clip)],check=True)
        clips.append(clip)
    listing=folder/"sadali-reel-concat.txt"
    listing.write_text("".join("file '"+x.name+"'\n" for x in clips))
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(out)],check=True)
