import pathlib, subprocess, random, hashlib

def render(images, lines, out, seed):
    if len(images) != 3 or len({hashlib.sha256(x).digest() for x in images}) != 3:
        raise ValueError("Three distinct portraits required")
    folder = pathlib.Path(out).parent
    rng = random.Random(seed)
    palettes = [("FFFFFF","6A274D"),("FFF0B5","48335E"),("FFFFFF","19545B"),("FFD9E8","51313C")]
    rng.shuffle(palettes)
    clips = []
    for i, (img, line) in enumerate(zip(images, lines)):
        src = folder / f"scene{i}.jpg"
        src.write_bytes(img)
        fg,bg = palettes[i]
        words = line.split()
        rows = []
        row = ""
        for word in words:
            if row and len(row+" "+word)>26:
                rows.append(row); row=word
            else:
                row=(row+" "+word).strip()
        if row: rows.append(row)
        # ASS supports shaped Sinhala via libass/HarfBuzz and Noto Sans Sinhala.
        ass = folder / f"scene{i}.ass"
        def bgr(h): return h[4:6]+h[2:4]+h[:2]
        body = r"{\an5\move(540,1090,540,960,0,650)\fad(450,600)}"+r"\N".join(rows)
        ass.write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Love,Noto Sans Sinhala,56,&H00"+bgr(fg)+",&H00FFFFFF,&H38"+bgr(bg)+",&H50"+bgr(bg)+",-1,0,0,0,100,100,0,0,3,18,0,5,90,90,90,1\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\nDialogue: 0,0:00:00.30,0:00:04.80,Love,,0,0,0,,"+body+"\n",encoding="utf-8")
        clip = folder / f"clip{i}.mp4"
        zoom = "min(zoom+0.0008,1.12)" if i%2==0 else "if(eq(on,0),1.12,max(1.0,zoom-0.0008))"
        pan_y = "(ih-ih/zoom)*(1-on/149)" if i%2==0 else "(ih-ih/zoom)*on/149"
        vf = f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='{pan_y}':d=1:s=1080x1920:fps=30,eq=saturation=1.07,ass={ass.name},fade=t=in:st=0:d=0.3,fade=t=out:st=4.7:d=0.3,format=yuv420p"
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-i",str(src),"-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-vf",vf,"-t","5","-c:v","libx264","-preset","veryfast","-c:a","aac",str(clip)],cwd=folder,check=True)
        clips.append(clip)
    listing=folder/"concat.txt"
    listing.write_text("".join("file '"+p.name+"'\n" for p in clips))
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(out)],check=True)
