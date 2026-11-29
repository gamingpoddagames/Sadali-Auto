import os, sys, base64, datetime, random, pathlib, requests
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
rng = random.Random(day + slot)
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
if str(me.get("id")) != page or "sadali" not in me.get("name","").casefold():
    raise SystemExit("Page identity mismatch; refusing to post.")
print("Verified Sadali Page identity.")
if os.getenv("SADALI_PUBLISH_ENABLED") != "true" or os.getenv("SADALI_TEST") == "true":
    print("Preflight only. No image charges or publishing.")
    sys.exit(0)
posts = checked(requests.get(graph+"/"+page+"/published_posts", headers=headers, params={"fields":"id,message,created_time","limit":30},timeout=30),"Facebook duplicate check")
for post in posts.get("data",[]):
    msg = post.get("message","")
    created = datetime.datetime.fromisoformat(post["created_time"].replace("Z","+00:00")).astimezone(ZoneInfo("Asia/Colombo"))
    if created.date() == now.date() and msg.startswith(caption.split("\n")[0]):
        print("Slot already published."); sys.exit(0)
    if msg == caption:
        raise SystemExit("Caption repeated; refusing duplicate.")
photo = pathlib.Path("photos") / slot / (day+".jpg")
if photo.is_file():
    image = photo.read_bytes()
else:
    key = required("OPENAI_API_KEY")
    reference = pathlib.Path("assets/reference.png")
    if not reference.is_file():
        raise SystemExit("Upload assets/reference.png first.")
    outfit = rng.choice(["pastel cotton blouse","simple floral dress","light blue casual top","soft pink linen shirt","cream kurta"])
    scene = rng.choice(["sunlit veranda with tea","garden in morning sunlight","bright window with flowers"] if slot=="morning" else ["warm bedside lamp","cozy reading nook","quiet balcony at dusk"])
    prompt = f"Create a new natural portrait of the same fictional adult Sri Lankan woman as the supplied AI portrait. Preserve recognizable facial identity, age and features. Wearing {outfit}, in a {scene}, realistic lighting and candid expression. Modest everyday styling, no text, no logos. A distinct composition from the reference."
    with reference.open("rb") as f:
        result = checked(requests.post("https://api.openai.com/v1/images/edits",headers={"Authorization":"Bearer "+key},files={"image":("reference.png",f,"image/png")},data={"model":"gpt-image-1-mini","prompt":prompt,"size":"1024x1024","quality":"low","output_format":"jpeg"},timeout=240),"Image generation")
    image = base64.b64decode(result["data"][0]["b64_json"])
if not image.startswith(b"\xff\xd8"):
    raise SystemExit("Expected JPEG image; refusing upload.")
result = checked(requests.post(graph+"/"+page+"/photos",headers=headers,files={"source":("sadali.jpg",image,"image/jpeg")},data={"message":caption,"published":"true"},timeout=90),"Facebook upload")
if not result.get("id"):
    raise SystemExit("Facebook did not confirm photo ID.")
print("Published photo:",result["id"])
