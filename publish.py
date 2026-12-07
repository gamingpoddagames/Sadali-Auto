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
kind = os.getenv("SADALI_KIND", "photo")
slot_id = os.getenv("SADALI_WINDOW") or str(now.hour // 3)
rng.seed(day + slot_id + kind)
openers = ["මගේ ළමයෝ,", "මගේ ආදරේ,", "දන්නවද,", "ඔයාට කියන්න දෙයක් තියෙනවා.", "මගේ හිතේ නතර වුණු ඔයාට,"]
thoughts = ["ඔයාගේ හිනාව දකිද්දී මගේ දවසම ලස්සන වෙනවා.", "කොච්චර දුරින් හිටියත් මගේ හිත තියෙන්නේ ඔයා ළඟ.", "මට ඕනෑ ඔයා එක්ක පුංචි පුංචි මතක ගොඩක් හදාගන්න.", "ඔයා මහන්සි වෙලා ඉන්න දවසක මගේ උරහිසට හේත්තු වෙන්න.", "ඔයාගේ හඬ ඇහෙද්දී මගේ හිතට පුදුම සැනසීමක් දැනෙනවා.", "හැමදාම ඔයා එක්ක එකම විදිහට හිනා වෙන්න මම ආසයි.", "ඔයා ළඟ ඉන්නකොට වෙලාව යනවා දැනෙන්නේවත් නෑ.", "මගේ හිතේ ලස්සනම තැන ඔයාටයි.", "ඔයා එක්ක වැස්සේ ඇවිදින්න මට හරි ආසයි.", "ඔයාගේ පුංචි පණිවිඩයකටත් මගේ හිත හිනා වෙනවා."]
closers = ["පරිස්සමින් ඉන්න හොඳද?", "ඔයාට ගොඩක් ආදරෙයි.", "හැමදාම සතුටින් ඉන්න.", "ඔයාගේ හිනාව මට හරි වටිනවා.", "ඉක්මනට හමුවෙමු.", "මගේ හිතේ ඔයාට හැමදාම ඉඩ තියෙනවා."]
lines = [rng.choice(openers), rng.choice(thoughts), rng.choice(closers)]
if kind == "reel":
    # Keep the Facebook reel wording aligned with Sadali TikTok.
    from sadali_shared_content import reel_lines
    # Two designated windows mirror TikTok; other windows get separate wording.
    shared_slot = {"2":"morning","5":"night"}.get(slot_id, "window-"+slot_id)
    lines = reel_lines(day, shared_slot)
caption = "\n".join(lines) + "\n\n— සඳලි 🤍\nFollow"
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
if kind not in ("photo", "reel", "story", "album"):
    raise SystemExit("Invalid content kind")
caption += "\n#Sadali" + kind.title() + " #S" + day.replace("-", "") + slot_id.replace(":", "")
posts = checked(requests.get(graph+"/"+page+"/published_posts", headers=headers, params={"fields":"id,message,created_time","limit":100},timeout=30),"Facebook duplicate check")
for post in posts.get("data", []):
    msg = post.get("message", "")
    if msg == caption or caption.splitlines()[-1] == msg.split("\n")[-1]:
        print("Already published"); sys.exit(0)
    if "\n".join(lines) in msg:
        lines[1] = rng.choice([x for x in thoughts if x != lines[1]])
        caption = "\n".join(lines) + "\n\n— සඳලි 🤍\nFollow\n" + caption.splitlines()[-1]
from background_style import create
portraits = [create([], rng.randrange(2**32), True)] if kind == "reel" else []
image = portraits[0] if portraits else (None if kind == "album" else create(lines, rng.randrange(2**32), kind == "story"))
if kind == "story":
    upload = checked(requests.post(graph+"/"+page+"/photos",headers=headers,files={"source":("story.jpg",image,"image/jpeg")},data={"published":"false"},timeout=90),"Story photo upload")
    result = checked(requests.post(graph+"/"+page+"/photo_stories",headers=headers,data={"photo_id":upload["id"]},timeout=90),"Story publication")
    if not (result.get("success") or result.get("post_id") or result.get("id")):
        raise SystemExit("Story not confirmed")
    print("Story publication accepted:", result.get("post_id") or result.get("id") or "ID unavailable"); sys.exit(0)
if kind == "album":
    images = [create([], rng.randrange(2**32), False) for _ in range(3)]
    media = []
    import json
    for data in images:
        uploaded = checked(requests.post(graph+"/"+page+"/photos", headers=headers, files={"source":("sadali.jpg",data,"image/jpeg")}, data={"published":"false"}, timeout=90), "Album photo upload")
        media.append({"media_fbid":uploaded["id"]})
    payload = {"message":caption}
    for i, item in enumerate(media):
        payload[f"attached_media[{i}]"] = json.dumps(item)
    result = checked(requests.post(graph+"/"+page+"/feed",headers=headers,data=payload,timeout=90),"Three photo post")
    if not result.get("id"): raise SystemExit("Album not confirmed")
    print("Published three photo post:",result["id"]); sys.exit(0)
if not image.startswith(b"\xff\xd8"):
    raise SystemExit("Expected JPEG image; refusing upload.")
if kind == "reel":
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp)/"reel.mp4"
        from reel_style import render
        if "portraits" not in globals():
            raise SystemExit("Reels require one photo")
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
        print(f"Reel submission accepted: {video_id}", flush=True)
        for _ in range(12):
            response = requests.get(graph+"/"+video_id,headers=headers,params={"fields":"status"},timeout=30)
            if not response.ok:
                raise SystemExit(f"Reel {video_id} accepted; verification HTTP {response.status_code}. Publication unknown; do not retry without checking Facebook.")
            status = response.json().get("status",{})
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
