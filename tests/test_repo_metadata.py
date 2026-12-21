from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_about_script():
    path = ROOT / "scripts" / "set_github_about.py"
    spec = importlib.util.spec_from_file_location("set_github_about", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_github_topics_follow_github_rules():
    script = _load_about_script()
    topics = script.TOPICS
    assert 10 <= len(topics) <= 20
    assert len(set(topics)) == len(topics)
    for topic in topics:
        assert len(topic) <= 50
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", topic)
    for expected in (
        "fake-news-detection",
        "fact-checking",
        "deepfake-detection",
        "ai-generated-text-detection",
        "c2pa",
    ):
        assert expected in topics
    assert 20 <= len(script.DESCRIPTION) <= 350


def test_media_dependencies_are_ready_out_of_the_box():
    ml = (ROOT / "requirements-ml.txt").read_text(encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "Pillow>=10.0" in ml
    assert "ffmpeg" in dockerfile
