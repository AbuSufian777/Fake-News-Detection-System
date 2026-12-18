#!/usr/bin/env python3
"""Set the GitHub repository description, homepage and topics.

Usage::

    export GITHUB_TOKEN=ghp_...          # classic token with "repo" scope
    export DEMO_URL=https://huggingface.co/spaces/rdxhemadri/fake-news-detector
    python scripts/set_github_about.py

Optional: ``GITHUB_REPO`` (default: ``rdxhemadri/Fake-News-Detection-System``).
"""

from __future__ import annotations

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


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Set GITHUB_TOKEN to a GitHub classic token with repo scope.", file=sys.stderr)
        return 1

    repo = os.environ.get("GITHUB_REPO", "rdxhemadri/Fake-News-Detection-System")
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
