import base64
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.github.com"
README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- shipping:start -->"
END = "<!-- shipping:end -->"
NEXT_LABELS = {"OSS": "open-source release"}


def get(path):
    request = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def day(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%b %d, %Y")


def merged_last_30_days(repo):
    since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    result = get(f"/search/issues?q=repo:{repo}+is:pr+is:merged+merged:>={since}&per_page=1")
    return result["total_count"]


def release_row(name, repo):
    release = get(f"/repos/{repo}/releases/latest")
    latest = f"[{release['tag_name']}]({release['html_url']}) on {day(release['published_at'])}"
    activity = f"{merged_last_30_days(repo)} PRs merged in the last 30 days"
    return f"| **[{name}](https://github.com/{repo})** | {latest} | {activity} |"


def violeet_row():
    content = get("/repos/grippado/violeet/contents/docs/roadmap.json")["content"]
    roadmap = json.loads(base64.b64decode(content))
    milestones = roadmap["milestones"]
    shipped = sum(1 for m in milestones if m["state"] == "entregue")
    pending = [m for m in milestones if m["state"] != "entregue"]
    latest = f"{shipped} of {len(milestones)} milestones shipped"
    if pending:
        upcoming = NEXT_LABELS.get(pending[0]["id"], pending[0]["id"])
        latest += f", next: {upcoming}"
    activity = f"[roadmap](https://grippado.github.io/violeet/) updated {day(roadmap['updated'] + 'T00:00:00Z')}"
    return f"| **[violeet](https://github.com/grippado/violeet)** | {latest} | {activity} |"


def labor_city_row():
    repo = get("/repos/labor-city/city")
    latest = "[Numora](https://labor.city/numora/play/) playable on the web"
    activity = f"last push {day(repo['pushed_at'])}"
    return f"| **[labor-city](https://github.com/labor-city)** | {latest} | {activity} |"


def build_block():
    rows = [
        "| Project | Latest | Activity |",
        "|---|---|---|",
        release_row("flux", "grippado/flux"),
        release_row("dumps", "grippado/dumps"),
        violeet_row(),
        labor_city_row(),
    ]
    stamp = datetime.now(timezone.utc).strftime("%b %d, %Y")
    rows.append("")
    rows.append(f"<sub>Generated from the GitHub API by a daily workflow. Last run: {stamp}.</sub>")
    return "\n".join(rows)


def main():
    text = README.read_text()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(text):
        sys.exit("shipping markers not found in README.md")
    updated = pattern.sub(lambda _: f"{START}\n{build_block()}\n{END}", text)
    README.write_text(updated)


if __name__ == "__main__":
    main()
