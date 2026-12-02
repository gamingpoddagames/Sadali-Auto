import datetime, os, io, random
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import requests
styles=[("Classic Bow Midi",4490,["#C77891","#A99BD8","#79B9C7"]),("Garden Wrap Dress",3990,["#87B99C","#E8A78E","#849CCB"]),("Evening Maxi",5490,["#9A4867","#375D82","#417E70"]),("Pleated Summer Dress",3490,["#F0C16E","#C6A4D9","#81C5BC"])]
idx=int(os.getenv("FASHION_DESIGN",str(datetime.date.today().toordinal())))%len(styles)
name,price,colors=styles[idx]
im=Image.new("RGB",(1200,1200),"#FFF7F2")
d=ImageDraw.Draw(im)
def font(n): return ImageFont.truetype("DejaVuSans.ttf",n)
def center(x,y,s,n,fill="#513B49"): d.text((x,y),s,font=font(n),fill=fill,anchor="mt")
center(600,35,"SADALI FASHION",52)
center(600,110,name,40)
for i,c in enumerate(colors):
 x=200+400*i
 d.rounded_rectangle((x-182,185,x+182,960),radius=30,fill="#F3E7E4")
 # Fashion illustration, identical cut in each color
 top=[(x-65,330),(x-110,360),(x-145,450),(x-88,475),(x-62,415),(x-48,550),(x+48,550),(x+62,415),(x+88,475),(x+145,450),(x+110,360),(x+65,330),(x+38,370),(x-38,370)]
 d.polygon(top,fill=c)
 hem=[(x-48,550),(x+48,550),(x+145,850+idx*18),(x-145,850+idx*18)]
 d.polygon(hem,fill=c)
 d.line((x-48,550,x+48,550),fill="#594653",width=5)
 if idx==0:
  d.polygon([(x,550),(x-40,530),(x-40,575),(x,550),(x+40,530),(x+40,575)],fill="#594653")
 elif idx==1: d.line((x-40,370,x+48,550),fill="#594653",width=5)
 elif idx==2: d.line((x,370,x,550),fill="#594653",width=4)
 else:
  for j in range(-3,4): d.line((x+j*12,560,x+j*36,890),fill="#594653",width=2)
 d.ellipse((x-22,905,x+22,949),fill=c)
center(600,990,f"Estimated price: LKR {price:,}",42)
center(600,1055,f"Design SF-{idx+1:03d}  |  Three colour concepts",30)
center(600,1110,"Fashion concept • Tell us your favourite colour",27)
im.save("fashion-preview.jpg",quality=95)
if os.getenv("FASHION_PUBLISH")=="true":
 token=os.environ["FACEBOOK_PAGE_ACCESS_TOKEN"]
 page=os.environ["FACEBOOK_PAGE_ID"]
 base="https://graph.facebook.com/v23.0"
 headers={"Authorization":"Bearer "+token}
 r=requests.get(base+"/me",headers=headers,params={"fields":"id,name"},timeout=30);r.raise_for_status()
 assert page=="1431233010080401" and str(r.json()["id"])==page
 with open("fashion-preview.jpg","rb") as f:
  r=requests.post(base+"/"+page+"/photos",headers=headers,files={"source":f},data={"message":f"Sadali Fashion | {name} | SF-{idx+1:03d}\nDesign concept • Estimated price Rs. {price:,}\nඔයා කැමති පාට මොකක්ද?\n#SadaliFashion"},timeout=90)
  r.raise_for_status()
  print("Published:",r.json()["id"])
