#!/usr/bin/env python3
"""Set the GitHub repository description, homepage and topics.

Usage::

    python scripts/set_github_about.py

The script asks for your GitHub username and a classic token with the "repo"
scope. The token input is hidden, like a password. You can also set
``GITHUB_USERNAME`` and ``GITHUB_TOKEN`` in the environment to skip the
prompts.

Optional: ``GITHUB_REPO`` (default: ``<username>/Fake-News-Detection-System``)
and ``DEMO_URL``.
"""

from __future__ import annotations

import getpass
import json
import os
import sys
import urllib.error
import urllib.request

DESCRIPTION = (
    "3-stage fake news detector: live fact-checker lookup, RoBERTa and an "
    "offline TF-IDF fallback, plus a separate AI-generated text check, with an "
    "evidence trail"
)
TOPICS = [
    "fact-checking",
    "misinformation",
    "nlp",
    "roberta",
    "python",
    "flask",
    "osint",
    "ai-detection",
    "huggingface",
]


def _prompt(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        value = input(f"{label}{suffix}: ").strip()
    except EOFError:
        value = ""
    return value or default


def _credentials(repo: str) -> tuple[str, str]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    username = os.environ.get("GITHUB_USERNAME", "").strip()
    default_user = repo.split("/", 1)[0] if "/" in repo else "rdxhemadri"
    if token:
        return username or default_user, token

    if not username:
        username = _prompt("GitHub username", default_user)
    token = getpass.getpass("GitHub token (access token, hidden): ").strip()
    return username, token


def main() -> int:
    repo = os.environ.get("GITHUB_REPO", "").strip()
    username, token = _credentials(repo)
    if not token:
        print("A GitHub token with repo scope is required.", file=sys.stderr)
        return 1
    if not repo:
        repo = f"{username or 'rdxhemadri'}/Fake-News-Detection-System"

    demo_url = os.environ.get(
        "DEMO_URL", "https://huggingface.co/spaces/rdxhemadri/fake-news-detector"
    )
    payload = json.dumps(
        {
            "description": DESCRIPTION,
            "homepage": demo_url,
            "topics": TOPICS,
            "has_issues": True,
            "has_wiki": False,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}",
        data=payload,
        method="PATCH",
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "fnd-metadata-script",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"GitHub API error {exc.code}: {body}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"Request failed: {exc}", file=sys.stderr)
        return 1

    print(f"Updated {data.get('full_name')}")
    print(f"  description: {data.get('description')}")
    print(f"  homepage:    {data.get('homepage')}")
    print(f"  topics:      {', '.join(data.get('topics', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
