import io, random, math, pathlib, os, json
from PIL import ImageOps

_used = set()
_history = pathlib.Path('.sadali-image-history.json')
if os.getenv('SADALI_TRACK_IMAGES') == 'true' and _history.exists():
    _used.update(pathlib.Path(p) for p in json.loads(_history.read_text()))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def create(lines, seed, vertical=False):
    r = random.Random(seed)
    w,h = (1080,1920) if vertical else (1080,1350)
    palettes = [((35,20,65),(184,89,125)),((12,46,65),(79,143,150)),((52,22,48),(210,117,104)),((23,29,65),(109,84,163)),((24,52,48),(126,156,110))]
    a,b=r.choice(palettes)
    small=Image.new("RGB",(270,h//4))
    d=ImageDraw.Draw(small)
    for y in range(small.height):
        t=y/(small.height-1)
        d.line((0,y,270,y),fill=tuple(int(x+(z-x)*t) for x,z in zip(a,b)))
    im=small.resize((w,h))
    glow=Image.new("RGBA",(w,h))
    g=ImageDraw.Draw(glow)
    for _ in range(26):
        x,y=r.randrange(w),r.randrange(h)
        q=r.randrange(25,160)
        g.ellipse((x-q,y-q,x+q,y+q),fill=(255,220,195,r.randrange(10,65)))
    im=Image.alpha_composite(im.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(40)))
    photos = sorted(p for p in pathlib.Path('assets/photos').glob('*') if p.suffix.lower() in ('.jpg','.jpeg','.png','.webp'))
    available = [p for p in photos if p not in _used]
    if not available:
        # Never reset the used-photo history. A fresh original graphic is
        # preferable to recycling the same portrait.
        photos = []
    if available:
        selected = r.choice(available); _used.add(selected)
        if os.getenv('SADALI_TRACK_IMAGES') == 'true':
            _history.write_text(json.dumps(sorted(str(p) for p in _used)))
        with Image.open(selected) as source:
            photo = ImageOps.contain(ImageOps.exif_transpose(source).convert('RGB'), (w,h))
        im = Image.new('RGBA',(w,h),(35,25,40,255))
        im.paste(photo,((w-photo.width)//2,(h-photo.height)//2))
        if not lines:
            buf=io.BytesIO(); im.convert('RGB').save(buf,format='JPEG',quality=94); return buf.getvalue()
        overlay=Image.new('RGBA',(w,h)); od=ImageDraw.Draw(overlay)
        od.rectangle((0,int(h*.50),w,int(h*.92)),fill=(20,10,25,155))
        im=Image.alpha_composite(im,overlay)
    d=ImageDraw.Draw(im)
    for _ in range(0 if photos else 45):
        x,y=r.randrange(w),r.randrange(h)
        if h*.27<y<h*.74: continue
        q=r.randrange(2,8)
        d.ellipse((x-q,y-q,x+q,y+q),fill=(245,216,210,150))
    fontpath="/usr/share/fonts/truetype/noto/NotoSansSinhala-Regular.ttf"
    font=ImageFont.truetype(fontpath,54)
    brand=ImageFont.truetype(fontpath,42)
    if lines:
        rows=[]
        for line in lines:
            row=""
            for word in line.split():
                candidate=(row+" "+word).strip()
                if d.textlength(candidate,font=font)>w-180 and row:
                    rows.append(row); row=word
                else: row=candidate
            if row: rows.append(row)
            rows.append("")
        y=int(h*.51) if photos else (h-len(rows)*86)//2
        for row in rows:
            d.text((w//2,y),row,font=font,anchor="mt",fill="#fff5ef",stroke_width=1,stroke_fill="#503347")
            y+=86
    d.text((w//2,int(h*.87)),"සඳලි",font=brand,anchor="mm",fill="#ffe6dd")
    follow=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",68)
    d.text((w//2,int(h*.78)),"Follow",font=follow,anchor="mm",fill="#ffffff")
    buf=io.BytesIO()
    im.convert("RGB").save(buf,format="JPEG",quality=93)
    return buf.getvalue()
