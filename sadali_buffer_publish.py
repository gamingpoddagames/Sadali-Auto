"""Create an original Sadali reel and publish via the verified Buffer TikTok channel.
Requires SADALI_BUFFER_API_KEY and GH_TOKEN. Release markers prevent blind duplicate sends.
"""
import datetime
import hashlib
import json
import os
import pathlib
import random
import subprocess
import tempfile
import time
import re
from urllib.parse import quote, urlparse
from zoneinfo import ZoneInfo

import requests
from background_style import create
from reel_style import render
from scripts.buffer_tiktok_check import gql

REPO = "gamingpoddagames/Sadali-Auto"
TARGET = "sadalee1"
GITHUB = "https://api.github.com/repos/" + REPO
FIELDS = "id text channelId status externalLink sentAt"
CHECK_FIELDS = FIELDS + " schedulingType error { message }"

def github(method, path, **kwargs):
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"}
    response = requests.request(method, GITHUB + path, headers=headers, timeout=100, **kwargs)
    if method == "GET" and response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()

def release_asset(release_id, name, data, mime):
    existing = github("GET", "/releases/" + str(release_id))
    for a in existing["assets"]:
        if a["name"] == name:
            if a["state"] == "uploaded" and a["size"] == len(data):
                return a
            raise RuntimeError("Existing release asset is incomplete or mismatched: " + name)
    url = "https://uploads.github.com/repos/" + REPO + "/releases/" + str(release_id) + "/assets?name=" + quote(name)
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Content-Type": mime, "Accept": "application/vnd.github+json"}
    response = requests.post(url, headers=headers, data=data, timeout=180)
    response.raise_for_status()
    return response.json()

def channel_for(key):
    organizations = gql(key, "query { account { organizations { id } } }")["account"]["organizations"]
    found = []
    for org in organizations:
        channels = gql(key, """query($org:OrganizationId!){channels(input:{organizationId:$org}){id name service externalLink isDisconnected isLocked metadata {... on TiktokMetadata {defaultToReminders}}}}""", {"org": org["id"]})["channels"]
        for channel in channels:
            if str(channel.get("service", "")).lower() != "tiktok":
                continue
            url = urlparse(channel.get("externalLink") or "")
            profile = url.path.strip("/").lstrip("@").lower() if url.hostname in ("tiktok.com", "www.tiktok.com") else ""
            name = str(channel.get("name") or "").lstrip("@").lower()
            if name != TARGET and profile != TARGET:
                continue
            if url.hostname and profile != TARGET:
                raise RuntimeError("Buffer TikTok account mismatch")
            if channel.get("isDisconnected") or channel.get("isLocked") or (channel.get("metadata") or {}).get("defaultToReminders") is True:
                raise RuntimeError("Sadali channel is disconnected, locked or reminder-only")
            found.append(channel)
    if len(found) != 1:
        raise RuntimeError("Exactly one connected @" + TARGET + " TikTok channel required")
    return found[0]

def verify(key, channel, post_id, caption):
    data = gql(key, "query($id:PostId!){post(input:{id:$id}){" + CHECK_FIELDS + "}}", {"id": post_id})["post"]
    if data["channelId"] != channel["id"] or data["text"] != caption:
        raise RuntimeError("Buffer post identity mismatch")
    url = urlparse(data.get("externalLink") or "")
    published = (data.get("status") == "sent" and url.scheme == "https"
                 and url.hostname in ("tiktok.com", "www.tiktok.com")
                 and re.fullmatch(r"/@" + TARGET + r"/video/[0-9]+/?", url.path, re.I))
    status = data.get("status") or "unknown"
    method = data.get("schedulingType") or "unknown"
    print("Buffer status:", status, "Publishing method:", method,
          "TikTok link verified:", bool(published), flush=True)
    result = {"status": status, "automatic": method == "automatic",
              "verified": bool(published)}
    if published:
        result["url"] = "https://www.tiktok.com" + url.path
        print("PUBLISHED:", result["url"], flush=True)
    if status == "error":
        # Print the provider's display message, never the internal raw error or credentials.
        message = str((data.get("error") or {}).get("message") or "No provider explanation")
        message = re.sub(r"https?://\S+|[A-Za-z0-9_-]{45,}", "[redacted]", message)
        result["error"] = " ".join(message.split())[:400]
        print("Buffer publication error:", result["error"], flush=True)
    return result

def check_receipt(key, channel, receipt, wait=False):
    # A shareNow response of sending is normal; verify the existing post
    # without creating another copy. Read-only polls, bounded to two minutes.
    for attempt in range(9 if wait else 1):
        result = verify(key, channel, receipt["id"], receipt["caption"])
        if result["verified"] or result["status"] == "error" or not result["automatic"]:
            return result
        if not wait or attempt == 8:
            return result
        time.sleep(15)

def reconcile_recent(key, channel, now):
    results = []
    tags = {"sadali-tiktok-" + (now.date()-datetime.timedelta(days=i)).isoformat()[:7]
            for i in range(4)}
    prefixes = {"SADALI-" + (now.date()-datetime.timedelta(days=i)).isoformat() + "-" + slot
                for i in range(4) for slot in ("morning","night")}
    for tag in sorted(tags):
        release = github("GET", "/releases/tags/" + tag)
        if not release:
            continue
        for asset in release.get("assets", []):
            name = asset["name"]
            if not name.endswith("-receipt.json") or name[:-len("-receipt.json")] not in prefixes:
                continue
            response = requests.get(asset["browser_download_url"], timeout=40)
            response.raise_for_status()
            receipt = response.json()
            if receipt.get("target") != TARGET:
                raise RuntimeError("Stored TikTok receipt destination mismatch")
            result = check_receipt(key, channel, receipt)
            result["slot"] = name[:-len("-receipt.json")]
            results.append(result)
    folder = pathlib.Path("output/tiktok-status")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "recent.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print("RECENT TIKTOK STATUS:", json.dumps(results,ensure_ascii=False),flush=True)
    return results

def main():
    key = os.environ.get("SADALI_BUFFER_API_KEY", "").strip()
    if not key:
        raise SystemExit("Missing SADALI_BUFFER_API_KEY. No TikTok post attempted.")
    channel = channel_for(key)
    now = datetime.datetime.now(ZoneInfo("Asia/Colombo"))
    recent = reconcile_recent(key, channel, now)
    if os.getenv("SADALI_RECONCILE_ONLY") == "true":
        return
    slot = "morning" if now.hour < 12 else "night"
    day = now.date().isoformat()
    tag = "sadali-tiktok-" + day[:7]
    prefix = "SADALI-" + day + "-" + slot
    release = github("GET", "/releases/tags/" + tag)
    if release:
        assets = {a["name"]: a for a in release["assets"]}
        if prefix + "-receipt.json" in assets:
            response = requests.get(assets[prefix + "-receipt.json"]["browser_download_url"], timeout=40)
            response.raise_for_status()
            receipt = response.json()
            result = check_receipt(key, channel, receipt, wait=True)
            print("Previously submitted; no duplicate attempted")
            if not result["verified"]:
                raise RuntimeError("Existing TikTok submission not confirmed; inspect status before retrying")
            return
        if prefix + "-attempt.json" in assets:
            raise RuntimeError("Prior Buffer create attempt is uncertain; reconcile manually, do not duplicate")
    if os.environ.get("SADALI_BUFFER_PUBLISH_ENABLED", "false").lower() != "true":
        print("Channel verified, but SADALI_BUFFER_PUBLISH_ENABLED is not true; no post attempted")
        return
    from sadali_shared_content import reel_lines
    lines = reel_lines(day, slot)
    rng = random.Random(prefix)
    with tempfile.TemporaryDirectory() as tmp:
        folder = pathlib.Path(tmp)
        images = []
        for _ in range(1):
            for _attempt in range(8):
                picture = create([], rng.randrange(2**32), True)
                if hashlib.sha256(picture).digest() not in {hashlib.sha256(x).digest() for x in images}:
                    images.append(picture)
                    break
            else:
                raise RuntimeError("Unable to generate a unique reel photo")
        movie = folder / "sadali.mp4"
        render(images, lines, movie, rng.randrange(2**32))
        # Buffer fetches the video from a public GitHub release URL.
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(movie), "-vf", "scale=720:1280", "-c:v", "libx264", "-preset", "fast", "-b:v", "650k", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(folder / "upload.mp4")], check=True, timeout=600)
        media = (folder / "upload.mp4").read_bytes()
    if not 10000 < len(media) < 100 * 1024 * 1024 or media[4:8] != b"ftyp":
        raise RuntimeError("Invalid MP4")
    if not release:
        release = github("POST", "/releases", json={"tag_name": tag, "target_commitish": "main", "name": "Sadali TikTok videos " + day[:7], "body": "Original videos and publishing receipts.", "make_latest": "false"})
    filename = prefix + "-" + hashlib.sha256(media).hexdigest()[:12] + ".mp4"
    uploaded = release_asset(release["id"], filename, media, "video/mp4")
    media_url = "https://github.com/" + REPO + "/releases/download/" + tag + "/" + filename
    if uploaded.get("browser_download_url") != media_url:
        raise RuntimeError("Public release URL mismatch")
    public = requests.get(media_url, timeout=120)
    public.raise_for_status()
    if hashlib.sha256(public.content).digest() != hashlib.sha256(media).digest():
        raise RuntimeError("Public video integrity verification failed")
    caption = " ".join(lines) + " #සඳලි #Sadali #SinhalaLove"
    release_asset(release["id"], prefix + "-attempt.json", json.dumps({"target": TARGET, "sha256": hashlib.sha256(media).hexdigest()}).encode(), "application/json")
    result = gql(key, """mutation($input:CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess {post {id text channelId status externalLink sentAt}} ... on MutationError {message}}}""", {"input": {"text": caption, "channelId": channel["id"], "schedulingType": "automatic", "mode": "shareNow", "assets": [{"video": {"url": media_url, "metadata": {"thumbnailOffset": 1000}}}], "metadata": {"tiktok": {"isAiGenerated": True}}}})["createPost"]
    post = result.get("post") or {}
    if not post.get("id") or post.get("channelId") != channel["id"]:
        raise RuntimeError("Buffer did not confirm creation; do not blindly retry: " + str(result.get("message", "unknown")))
    release_asset(release["id"], prefix + "-receipt.json", json.dumps({"id": post["id"], "caption": caption, "target": TARGET}, ensure_ascii=False).encode(), "application/json")
    result = check_receipt(key, channel, {"id":post["id"],"caption":caption}, wait=True)
    folder = pathlib.Path("output/tiktok-status")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "latest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    if not result["verified"]:
        raise RuntimeError("TikTok publication not confirmed; receipt retained, no blind retry")

if __name__ == "__main__":
    main()
