#!/usr/bin/env python3
"""Create or update the Hugging Face Space with the demo files.

Usage::

    pip install -U huggingface_hub
    python scripts/deploy_space.py

The script asks for a Hugging Face token with write access when ``HF_TOKEN``
is not set. Optional: ``HF_SPACE_ID`` (default: ``rdxhemadri/fake-news-detector``).

The Space repo is cleaned before upload, so old files such as an old
``app.py`` cannot stay behind. If the Space exists with a different SDK
(for example Gradio), it is recreated as a Docker Space.
"""

from __future__ import annotations

import getpass
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPLOY_FOLDER = ROOT / "deploy" / "huggingface-space"


def _token() -> str:
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACEHUB_API_TOKEN")
    if token:
        return token.strip()
    if not sys.stdin.isatty():
        return ""
    return getpass.getpass("Hugging Face token (write access, hidden): ").strip()


def _stage() -> Path:
    """Put the Space files and the app code into one temporary folder."""
    staging = Path(tempfile.mkdtemp(prefix="fnd-space-"))
    for name in ("app.py", "requirements.txt", "requirements-ml.txt"):
        shutil.copy2(ROOT / name, staging / name)
    for name in ("fnd", "templates", "static"):
        shutil.copytree(
            ROOT / name,
            staging / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    for name in ("Dockerfile", "README.md"):
        shutil.copy2(DEPLOY_FOLDER / name, staging / name)
    return staging


def main() -> int:
    token = _token()
    if not token:
        print("Set HF_TOKEN to a Hugging Face token with write access.", file=sys.stderr)
        return 1

    try:
        from huggingface_hub import HfApi
        from huggingface_hub.errors import RepositoryNotFoundError
    except ImportError:
        print("Install the client first: pip install -U huggingface_hub", file=sys.stderr)
        return 1

    if not (DEPLOY_FOLDER / "Dockerfile").is_file():
        print(f"Missing {DEPLOY_FOLDER / 'Dockerfile'}", file=sys.stderr)
        return 1

    repo_id = os.environ.get("HF_SPACE_ID", "rdxhemadri/fake-news-detector")
    api = HfApi(token=token)

    try:
        info = api.space_info(repo_id=repo_id, token=token)
    except RepositoryNotFoundError:
        info = None

    if info is not None and info.sdk != "docker":
        print(
            f"Existing Space uses SDK '{info.sdk}', not 'docker'. "
            "Recreating it as a Docker Space.",
            file=sys.stderr,
        )
        api.delete_repo(repo_id=repo_id, repo_type="space", token=token)
        info = None

    if info is None:
        api.create_repo(
            repo_id=repo_id,
            repo_type="space",
            space_sdk="docker",
            exist_ok=True,
        )

    staging = _stage()
    try:
        api.upload_folder(
            folder_path=str(staging),
            repo_id=repo_id,
            repo_type="space",
            commit_message="Deploy Fake News Detector demo",
            delete_patterns="*",
        )
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    try:
        api.restart_space(repo_id=repo_id, factory_reboot=True)
    except Exception as exc:  # noqa: BLE001 - the upload already triggers a build
        print(f"Note: could not trigger a factory rebuild automatically: {exc}")

    print(f"Space ready: https://huggingface.co/spaces/{repo_id}")
    print("The first build takes several minutes because the models are downloaded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
