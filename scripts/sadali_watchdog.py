"""Monitor Sadali GitHub publishing runs; retry only failures before any publishing step."""
import datetime
import json
import os
import urllib.error
import urllib.request

REPO = os.environ["GH_REPO"]
TOKEN = os.environ["GH_TOKEN"]
BASE = "https://api.github.com/repos/" + REPO
WORKFLOWS = {"sadali.yml": "Facebook", "sadali-tiktok.yml": "TikTok"}
PUBLISH_STEPS = {"Publish selected content", "Publish scheduled or requested batch", "Create and submit original Sadali TikTok reel through Buffer"}

def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            body = response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"GitHub API {method} {path}: HTTP {exc.code}") from exc

def report(run, platform, message):
    title = "[Sadali Watchdog] " + platform + " publishing needs attention"
    issues = api("GET", "/issues?state=open&per_page=100")
    existing = next((x for x in issues if x.get("title") == title and "pull_request" not in x), None)
    body = ("Automated publishing check detected an unresolved failure.\n\n"
            + "Workflow: " + platform + "\nRun: " + run["html_url"] + "\n"
            + "Reason: " + message + "\n\n"
            + "The watchdog deliberately avoids blind retries after a publishing step starts, "
            + "because they could create duplicate posts. Check credentials, account access, "
            + "platform limits and the run logs. The next scheduled run remains enabled.")
    if existing:
        api("POST", f"/issues/{existing['number']}/comments", {"body": body})
    else:
        api("POST", "/issues", {"title": title, "body": body})

def main():
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=36)
    for workflow, platform in WORKFLOWS.items():
        runs = api("GET", "/actions/workflows/" + workflow + "/runs?per_page=30").get("workflow_runs", [])
        checked = 0
        for run in runs:
            created = datetime.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
            if created < since:
                continue
            if run.get("status") != "completed" or run.get("conclusion") != "failure":
                continue
            checked += 1
            jobs = api("GET", f"/actions/runs/{run['id']}/jobs?per_page=100").get("jobs", [])
            failed_steps = [s for job in jobs for s in job.get("steps", []) if s.get("conclusion") == "failure"]
            publishing_started = any(
                s.get("name") in PUBLISH_STEPS and s.get("status") == "completed"
                for job in jobs for s in job.get("steps", [])
            )
            # A publish step may have submitted a post before returning failure.
            # Retry ONLY preflight/setup failures and only once.
            if not publishing_started and run.get("run_attempt", 1) == 1:
                try:
                    api("POST", f"/actions/runs/{run['id']}/rerun-failed-jobs")
                    print("Safely retried pre-publish failure:", run["html_url"])
                    continue
                except Exception as exc:
                    print("Retry API rejected:", exc)
            reason = "Publishing may have started; no blind retry" if publishing_started else "Retry exhausted or rejected"
            report(run, platform, reason + "; failed steps: " + ", ".join(s.get("name", "?") for s in failed_steps))
            print("Reported:", run["html_url"])
        print(platform, "failed runs examined:", checked)
if __name__ == "__main__":
    main()
