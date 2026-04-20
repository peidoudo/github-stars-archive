#!/usr/bin/env python3

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


API_ROOT = "https://api.github.com"


def github_request(path, token, params=None):
    url = f"{API_ROOT}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "github-stars-archive",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )

    try:
        with urllib.request.urlopen(request) as response:
            payload = response.read().decode("utf-8")
            return json.loads(payload)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API request failed: {exc.code} {body}") from exc


def fetch_starred_repositories(token):
    page = 1
    repos = []

    while True:
        batch = github_request(
            "/user/starred",
            token,
            params={"per_page": 100, "page": page},
        )
        if not batch:
            return repos

        repos.extend(batch)
        page += 1


def normalize_repo(repo):
    topics = repo.get("topics") or []
    owner = repo["owner"]["login"]
    return {
        "full_name": repo["full_name"],
        "name": repo["name"],
        "owner": owner,
        "html_url": repo["html_url"],
        "description": repo.get("description") or "",
        "language": repo.get("language") or "",
        "stargazers_count": repo.get("stargazers_count") or 0,
        "forks_count": repo.get("forks_count") or 0,
        "open_issues_count": repo.get("open_issues_count") or 0,
        "updated_at": repo.get("updated_at") or "",
        "homepage": repo.get("homepage") or "",
        "topics": topics,
        "license": (repo.get("license") or {}).get("spdx_id") or "",
        "archived": bool(repo.get("archived")),
        "fork": bool(repo.get("fork")),
        "default_branch": repo.get("default_branch") or "",
        "readme_url": f"{repo['html_url']}#readme",
        "owner_url": f"https://github.com/{owner}",
    }


def build_markdown(repos, generated_at):
    languages = Counter(repo["language"] for repo in repos if repo["language"])
    topics = Counter(topic for repo in repos for topic in repo["topics"])

    lines = [
        "# GitHub Stars Archive",
        "",
        f"Generated at: `{generated_at}`",
        "",
        f"Total starred repositories: **{len(repos)}**",
        "",
        "## Top Languages",
        "",
    ]

    if languages:
        for language, count in languages.most_common(12):
            lines.append(f"- {language}: {count}")
    else:
        lines.append("- No language metadata found.")

    lines.extend(["", "## Top Topics", ""])
    if topics:
        for topic, count in topics.most_common(20):
            lines.append(f"- {topic}: {count}")
    else:
        lines.append("- No topic metadata found.")

    lines.extend(["", "## Repositories", ""])
    for repo in sorted(repos, key=lambda item: item["full_name"].lower()):
        meta = []
        if repo["language"]:
            meta.append(repo["language"])
        if repo["license"]:
            meta.append(repo["license"])
        if repo["archived"]:
            meta.append("archived")
        if repo["fork"]:
            meta.append("fork")

        lines.append(f"### [{repo['full_name']}]({repo['html_url']})")
        if repo["description"]:
            lines.append(repo["description"])
        if meta:
            lines.append("")
            lines.append(f"- Meta: {', '.join(meta)}")
        lines.append(f"- README: [Open]({repo['readme_url']})")
        lines.append(f"- Owner: [{repo['owner']}]({repo['owner_url']})")
        lines.append(f"- Stars: {repo['stargazers_count']}")
        lines.append(f"- Updated: {repo['updated_at']}")
        if repo["homepage"]:
            lines.append(f"- Homepage: {repo['homepage']}")
        if repo["topics"]:
            lines.append(f"- Topics: {', '.join(repo['topics'])}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="Export GitHub starred repositories.")
    parser.add_argument(
        "--output-dir",
        default="stars",
        help="Directory where archive files will be written.",
    )
    args = parser.parse_args()

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("Missing GITHUB_TOKEN environment variable.", file=sys.stderr)
        sys.exit(1)

    repos = [normalize_repo(repo) for repo in fetch_starred_repositories(token)]
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    output_dir = Path(args.output_dir)
    data_dir = output_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "generated_at": generated_at,
        "total_count": len(repos),
        "repositories": repos,
    }

    (data_dir / "stars.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "README.md").write_text(
        build_markdown(repos, generated_at),
        encoding="utf-8",
    )

    print(f"Exported {len(repos)} starred repositories to {output_dir}")


if __name__ == "__main__":
    main()
