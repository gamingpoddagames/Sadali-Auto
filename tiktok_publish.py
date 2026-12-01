"""Sadali TikTok direct video publishing via official Content Posting API."""
import os, pathlib, random, tempfile, datetime, time, requests
from zoneinfo import ZoneInfo
from background_style import create
from reel_style import render

API = "https://open.tiktokapis.com/v2"
token = os.environ.get("TIKTOK_ACCESS_TOKEN","").strip()
if not token:
    raise SystemExit("TIKTOK_ACCESS_TOKEN missing; authorize TikTok video.publish first")
headers = {"Authorization":"Bearer "+token, "Content-Type":"application/json"}
def api(path, payload):
    r = requests.post(API+path, headers=headers, json=payload, timeout=45)
    r.raise_for_status()
    body = r.json()
    if body.get("error",{}).get("code") not in ("ok",None):
        raise RuntimeError("TikTok API error: "+str(body["error"].get("code")))
    return body.get("data",{})
creator = api("/post/publish/creator_info/query/",{})
expected_username = os.environ.get("TIKTOK_EXPECTED_USERNAME","sadalee1").lstrip("@").lower()
actual_username = str(creator.get("creator_username","")).lstrip("@").lower()
if actual_username != expected_username:
    raise SystemExit("TikTok account mismatch: expected @"+expected_username+"; refusing publication")
options = creator.get("privacy_level_options",[])
if "PUBLIC_TO_EVERYONE" not in options:
    raise SystemExit("Public publishing not permitted for this TikTok account/app. No draft created.")
now = datetime.datetime.now(ZoneInfo("Asia/Colombo"))
seed = now.strftime("%Y%m%d%H")
rng = random.Random(seed)
lines = [
    "මගේ ආදරේ,",
    rng.choice(["ඔයාගේ හිනාව මගේ දවසට ලස්සනක්.", "දුරින් හිටියත් මගේ හිත ඔයා ළඟ.", "මට ඕනෑ ඔයා එක්ක ලස්සන මතක හදන්න.", "ඔයා ළඟ ඉන්න වෙලාව මට හරි වටිනවා."]),
    "පරිස්සමින් ඉන්න. ආදරෙයි."
]
if os.environ.get("TIKTOK_PUBLISH_ENABLED") != "true":
    print("TikTok creator authorization verified; publishing disabled.")
    raise SystemExit(0)
with tempfile.TemporaryDirectory() as temp:
    output = pathlib.Path(temp)/"sadali.mp4"
    frames = [create([],rng.randrange(2**32),True) for _ in range(3)]
    render(frames, lines, output, rng.randrange(2**32))
    size = output.stat().st_size
    if size > 64*1024*1024:
        raise SystemExit("Video exceeds configured 64 MB single-chunk limit")
    title = " ".join(lines)+" #Sadali #සඳලි #SinhalaLove"
    result = api("/post/publish/video/init/", {
        "post_info":{"title":title[:150],"privacy_level":"PUBLIC_TO_EVERYONE",
                     "disable_duet":False,"disable_comment":False,"disable_stitch":False,
                     "video_cover_timestamp_ms":1000},
        "source_info":{"source":"FILE_UPLOAD","video_size":size,
                       "chunk_size":size,"total_chunk_count":1}
    })
    upload_url = result["upload_url"]
    if not upload_url.startswith("https://"):
        raise RuntimeError("Invalid TikTok upload URL")
    with output.open("rb") as stream:
        response = requests.put(upload_url,data=stream,headers={
            "Content-Type":"video/mp4","Content-Length":str(size),
            "Content-Range":f"bytes 0-{size-1}/{size}"},timeout=240)
    response.raise_for_status()
    publish_id = result["publish_id"]
    print("TikTok upload accepted; publish_id:",publish_id)
    for _ in range(12):
        time.sleep(10)
        status = api("/post/publish/status/fetch/",{"publish_id":publish_id})
        state = status.get("status")
        if state == "PUBLISH_COMPLETE":
            print("TikTok published",status.get("publicaly_available_post_id",[]));break
        if state == "FAILED":
            raise RuntimeError("TikTok publication failed: "+str(status.get("fail_reason")))
    else:
        print("Upload accepted; publishing not yet confirmed. Check TikTok status.")
