#!/usr/bin/env python3
"""Create or update the Hugging Face Space with the demo files.

Usage::

    pip install -U huggingface_hub
    export HF_TOKEN=hf_...            # token with write access
    python scripts/deploy_space.py

Optional: set ``HF_SPACE_ID`` (default: ``rdxhemadri/fake-news-detector``).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACEHUB_API_TOKEN")
    if not token:
        print("Set HF_TOKEN to a Hugging Face token with write access.", file=sys.stderr)
        return 1

    try:
        from huggingface_hub import HfApi
    except ImportError:
        print("Install the client first: pip install -U huggingface_hub", file=sys.stderr)
        return 1

    repo_id = os.environ.get("HF_SPACE_ID", "rdxhemadri/fake-news-detector")
    folder = Path(__file__).resolve().parent.parent / "deploy" / "huggingface-space"
    if not (folder / "Dockerfile").is_file():
        print(f"Missing {folder / 'Dockerfile'}", file=sys.stderr)
        return 1

    api = HfApi(token=token)
    api.create_repo(repo_id=repo_id, repo_type="space", space_sdk="docker", exist_ok=True)
    api.upload_folder(
        folder_path=str(folder),
        repo_id=repo_id,
        repo_type="space",
        commit_message="Deploy Fake News Detector demo",
    )
    print(f"Space ready: https://huggingface.co/spaces/{repo_id}")
    print("The first build takes several minutes because the models are downloaded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
