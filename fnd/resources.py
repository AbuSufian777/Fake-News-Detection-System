"""Locate templates, static files and model files in a checkout or a wheel."""

from __future__ import annotations

import sys
from pathlib import Path


def resource_root() -> Path:
    """Return the folder that holds ``templates/``, ``static/`` and ``models/``.

    In a source checkout or an editable install this is the repository root.
    For a normal wheel install, setuptools copies the files to
    ``<prefix>/share/fnd``.
    """
    repo_root = Path(__file__).resolve().parent.parent
    if (repo_root / "templates").is_dir():
        return repo_root
    candidates = [Path(sys.prefix), Path(sys.executable).resolve().parent.parent]
    for base in candidates:
        candidate = base / "share" / "fnd"
        if (candidate / "templates").is_dir():
            return candidate
    return repo_root
