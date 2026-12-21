"""Shared pytest fixtures."""

from __future__ import annotations

import pytest
from helpers import FakeModel

from fnd.config import Settings
from fnd.detector import Detector


@pytest.fixture(autouse=True)
def _disable_dotenv(monkeypatch):
    """A developer's local .env file must not change test results."""
    monkeypatch.setenv("FND_DISABLE_DOTENV", "1")


@pytest.fixture
def settings() -> Settings:
    return Settings(enable_web_check=False, cache_ttl_seconds=0, max_content_chars=5_000)


@pytest.fixture
def detector(settings: Settings) -> Detector:
    return Detector(
        settings,
        transformer=FakeModel("Fake", 91.5),
        legacy=FakeModel("Real", 60.0),
        web_checker=None,
    )
