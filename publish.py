import os, sys, base64, datetime, random, pathlib, requests, subprocess, tempfile, time
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

def required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit("Missing configuration: " + name)
    return value

def checked(response, service):
    if not response.ok:
        raise SystemExit(f"{service} failed (HTTP {response.status_code}); check permissions/configuration.")
    return response.json()

now = datetime.datetime.now(ZoneInfo("Asia/Colombo"))
slot = os.getenv("SADALI_SLOT") or ("morning" if now.hour < 12 else "night")
if slot not in ("morning", "night"):
    raise SystemExit("Invalid slot")
day = now.date().isoformat()
rng = random.Random(day + slot + os.getenv("SADALI_KIND","photo"))
morning = ["අදත් ලස්සනට හිනා වෙලා ඉන්න ළමයෝ.", "හිතට සැනසීමක් දැනෙන ලස්සන දවසක් වේවා.", "අද දවස ආදරෙන් පටන් ගමු.", "පුංචි හිනාවක් වුණත් කෙනෙකුගේ දවස ලස්සන කරනවා.", "උදේම ඔයාට ලස්සන පැතුමක්."]
night = ["අද මහන්සි වුණ හිතට දැන් ටිකක් විවේක දෙන්න.", "හෙට අලුත් දවසක්. අද දුක හිතේ තියාගෙන නිදාගන්න එපා.", "හිත නිවෙන ලස්සන හීනයක් දකින්න.", "දවස අවසානයේ හිතට ඕනෑ පුංචි සැනසීමක්.", "අද දවස කොහොම ගෙවුණත් හෙට ගැන බලාපොරොත්තුවක් තියාගන්න."]
love = ["ආදරේ කියන්නේ එකිනෙකා තේරුම් ගන්න එක.", "හිතට දැනෙන ආදරේ වචනවලට වඩා වටිනවා.", "ඔයාට ඔයා ගැනත් ආදරයක් තියෙන්න ඕනෑ.", "කෙනෙක් වෙනුවෙන් පුංචි වෙලාවක් වෙන් කරන එකත් ආදරයක්.", "හොඳ ආදරයක් හිතට බයක් නෙවෙයි සැනසීමක් ගේනවා.", "ආදරේ ලස්සන වෙන්නේ ගෞරවයත් එක්ක.", "අපි හැමෝටම හිතේ තියෙන දේ අහගෙන ඉන්න කෙනෙක් ඕනෑ."]
caption = ("සුබ උදෑසනක්! ☀️" if slot == "morning" else "සුබ රාත්‍රියක්! 🌙") + "\n\n" + rng.choice(morning if slot == "morning" else night) + " " + rng.choice(love) + "\n\n— Sadali 🤍\nAI නිර්මාණය කළ ඡායාරූපයකි."
page = required("FACEBOOK_PAGE_ID")
token = required("FACEBOOK_PAGE_ACCESS_TOKEN")
if not page.isdecimal():
    raise SystemExit("Invalid Facebook Page ID")
graph = "https://graph.facebook.com/v23.0"
headers = {"Authorization": "Bearer " + token}
me = checked(requests.get(graph+"/me", headers=headers, params={"fields":"id,name"}, timeout=30), "Facebook identity")
if page != "1431233010080401" or str(me.get("id")) != page or me.get("name","").strip().casefold() not in ("sadali", "සඳලි", "sandali"):
    raise SystemExit("Page identity mismatch; refusing to post.")
print("Verified Sadali Page identity.")
if os.getenv("SADALI_PUBLISH_ENABLED") != "true" or os.getenv("SADALI_TEST") == "true":
    print("Preflight only. No image charges or publishing.")
    sys.exit(0)
kind = os.getenv("SADALI_KIND", "photo")
if os.getenv("SADALI_EXTRA_REEL") == "true" and kind == "reel":
    rng.seed(day + "animated-extra-reel-v1")
    caption = "හිතට දැනෙන ආදරයක්... ❤️\n\nආදරේ කියන්නේ ළඟින් ඉන්න එක විතරක් නෙවෙයි. දුරින් හිටියත් හිතට දැනෙන එකයි.\n\n— Sadali 🤍\nAI නිර්මාණය කළ ඡායාරූපයකි."
caption += "\n" + ("#SadaliReel" if kind == "reel" else "#SadaliPhoto")
posts = checked(requests.get(graph+"/"+page+"/published_posts", headers=headers, params={"fields":"id,message,created_time","limit":30},timeout=30),"Facebook duplicate check")
for post in posts.get("data",[]):
    msg = post.get("message","")
    created = datetime.datetime.fromisoformat(post["created_time"].replace("Z","+00:00")).astimezone(ZoneInfo("Asia/Colombo"))
    if created.date() == now.date() and msg.startswith(caption.split("\n")[0]) and ((kind == "reel") == (msg.endswith("🎬") or msg.endswith("#SadaliReel"))):
        print("Slot already published."); sys.exit(0)
    if msg == caption:
        raise SystemExit("Caption repeated; refusing duplicate.")
kind = os.getenv("SADALI_KIND", "photo")
if kind not in ("photo", "reel"):
    raise SystemExit("Invalid content kind")
photo = pathlib.Path("photos") / slot / (day + ("-reel" if kind == "reel" else "") + ".jpg")
uploaded = pathlib.Path("932342664_2170059693622999_3315160151307546011_n.jpg")
if os.getenv("SADALI_FIRST_POST") == "true" and kind == "photo":
    if not uploaded.is_file():
        raise SystemExit("Uploaded photo missing")
    image = uploaded.read_bytes()
elif photo.is_file():
    image = photo.read_bytes()
else:
    key = os.getenv("OPENAI_API_KEY", "").strip()
    reference = pathlib.Path("assets/reference.png")
    if not reference.is_file():
        reference = uploaded
    if not reference.is_file():
        raise SystemExit("Upload assets/reference.png first.")
    outfits = ["pastel cotton blouse","simple floral dress","light blue casual top","soft pink linen shirt","cream kurta","lavender sundress","sage green blouse","white cotton dress"]
    scenes = ["sunlit veranda with tea","garden in morning sunlight","bright window with flowers","Sri Lankan beach at sunrise","quiet lakeside path","flower market","cafe courtyard","tea estate viewpoint","rainy window with a cup of tea"] if slot=="morning" else ["warm bedside lamp","cozy reading nook","quiet balcony at dusk","rainy evening cafe","sunset beach","garden lanterns","veranda under the stars","quiet living room with a book"]
    def make_portrait(outfit, scene):
        prompt = f"Create a new natural portrait of the same fictional adult Sri Lankan woman as the supplied AI portrait. Preserve recognizable facial identity, age and features. Wearing {outfit}, in a {scene}, realistic lighting and candid expression. Modest everyday styling, no text, no logos. A distinct composition from the reference."
        if key:
            with reference.open("rb") as f:
                result = checked(requests.post("https://api.openai.com/v1/images/edits",headers={"Authorization":"Bearer "+key},files={"image":(reference.name,f,"image/jpeg" if reference.suffix.lower() in (".jpg",".jpeg") else "image/png")},data={"model":"gpt-image-1-mini","prompt":prompt,"size":"1024x1536","quality":"low","output_format":"jpeg"},timeout=240),"Image generation")
            return base64.b64decode(result["data"][0]["b64_json"])
        else:
            from free_image import generate
            return generate(reference, outfit, scene, rng.randrange(2**32))
    if kind == 'reel':
        portraits = [make_portrait(o, s) for o,s in zip(rng.sample(outfits,3),rng.sample(scenes,3))]
        image = portraits[0]
    else:
        image = make_portrait(rng.choice(outfits),rng.choice(scenes))

if not image.startswith(b"\xff\xd8"):
    raise SystemExit("Expected JPEG image; refusing upload.")
if kind == "reel":
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)/"reel.mp4"
        from reel_style import render
        if "portraits" not in globals():
            raise SystemExit("Reels require three new distinct images")
        message = caption.split("\n\n")[1]
        parts = [s.strip()+"." for s in message.split(".") if s.strip()]
        lines = [parts[0], parts[1] if len(parts)>1 else "ආදරේ හිතට දැනෙන දෙයක්.", "ආදරෙන්, සඳලි"]
        render(portraits, lines, out, rng.randrange(2**32))
        endpoint = graph+"/"+page+"/video_reels"
        start = checked(requests.post(endpoint,headers=headers,data={"upload_phase":"start"},timeout=30),"Reel session")
        video_id = start["video_id"]
        upload_url = start["upload_url"]
        if urlparse(upload_url).scheme != "https" or urlparse(upload_url).hostname != "rupload.facebook.com":
            raise SystemExit("Unexpected upload host")
        with out.open("rb") as stream:
            checked(requests.post(upload_url,headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(out.stat().st_size),"Content-Type":"application/octet-stream"},data=stream,timeout=180),"Reel upload")
        finish = checked(requests.post(endpoint,headers=headers,data={"upload_phase":"finish","video_id":video_id,"video_state":"PUBLISHED","description":caption},timeout=60),"Reel publish request")
        if not finish.get("success"):
            raise SystemExit("Reel publish not accepted")
        for _ in range(12):
            status = checked(requests.get(graph+"/"+video_id,headers=headers,params={"fields":"status"},timeout=30),"Reel status").get("status",{})
            if status.get("publishing_phase",{}).get("status") == "complete":
                print("Reel published:",video_id); sys.exit(0)
            if status.get("video_status") == "error":
                raise SystemExit("Reel processing error")
            time.sleep(10)
        raise SystemExit("Reel accepted but publication not confirmed; inspect Facebook before retrying.")
result = checked(requests.post(graph+"/"+page+"/photos",headers=headers,files={"source":("sadali.jpg",image,"image/jpeg")},data={"message":caption,"published":"true"},timeout=90),"Facebook upload")
if not result.get("id"):
    raise SystemExit("Facebook did not confirm photo ID.")
print("Published photo:",result["id"])
