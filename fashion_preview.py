import datetime, os, random
import torch, requests
from diffusers import StableDiffusionXLPipeline
from PIL import Image, ImageDraw, ImageFont
styles=[("Satin Cowl Midi",4490,"satin cowl neckline midi dress with slim straps", "dusty rose, lavender, sage green"),("Linen Tie Waist",3990,"tailored linen midi dress with short sleeves and tied waist","butter yellow, sky blue, peach"),("Evening Maxi",5490,"elegant A-line maxi dress with square neck and gathered sleeves","burgundy, navy, emerald"),("Korean Pleated Dress",3490,"modern Korean fashion pleated midi dress with fitted bodice","blush pink, lilac, mint")]
idx=int(os.getenv("FASHION_DESIGN") or datetime.date.today().toordinal())%len(styles)
name,price,cut,colors=styles[idx]
torch.set_num_threads(min(4,os.cpu_count() or 2))
device="cuda" if torch.cuda.is_available() else "cpu"
pipe=StableDiffusionXLPipeline.from_pretrained("segmind/SSD-1B",torch_dtype=torch.float16 if device=="cuda" else torch.float32,use_safetensors=True,variant="fp16" if device=="cuda" else None,low_cpu_mem_usage=True)
pipe.to(device)
pipe.enable_attention_slicing()
if hasattr(pipe.vae, 'enable_slicing'):
    pipe.vae.enable_slicing()
prompt=f"Photorealistic high-end fashion ecommerce editorial, triptych of exactly three full length photos of the same adult South Asian female model in the identical {cut}, three fabric colors left to right: {colors}. Same cut, identical seams and neckline, each model separated, head to toe visible, natural skin, daylight fashion studio, cream background, detailed fabric texture, no text."
with torch.inference_mode():
 photo=pipe(prompt=prompt,negative_prompt="drawing, illustration, cartoon, CGI, bad anatomy, blurry, cropped dress, text, watermark",width=1152,height=896,num_inference_steps=20,guidance_scale=9,generator=torch.Generator(device=device).manual_seed(datetime.date.today().toordinal()+idx)).images[0]
im=Image.new("RGB",(1152,1100),"#FFF5F1")
im.paste(photo,(0,100))
d=ImageDraw.Draw(im)
def center(y,s,n):
 d.text((576,y),s,font=ImageFont.truetype("DejaVuSans.ttf",n),anchor="mt",fill="#503745")
center(12,"SADALI FASHION",42)
center(62,name,26)
center(1005,f"Estimated price: Rs. {price:,} | SF-{idx+1:03d}",30)
center(1050,"Design concept | Three colour ideas",24)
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
