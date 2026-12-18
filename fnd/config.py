"""Runtime configuration.

Every value can be changed with an environment variable, so the app behaves
the same in development, in Docker and on a server. No secret is baked into
the code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

DEFAULT_TRUSTED_SOURCES: tuple[str, ...] = (
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "bbc.co.uk",
    "nytimes.com",
    "theguardian.com",
    "washingtonpost.com",
    "npr.org",
    "thehindu.com",
    "indiatimes.com",
    "ndtv.com",
    "aljazeera.com",
)

DEFAULT_FACT_CHECKERS: tuple[str, ...] = (
    "snopes.com",
    "politifact.com",
    "factcheck.org",
    "altnews.in",
    "boomlive.in",
    "fullfact.org",
)


def _env_str(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else default


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int, *, minimum: int = 1) -> int:
    raw = os.environ.get(name)
    if not raw or not raw.strip():
        return default
    try:
        return max(minimum, int(raw))
    except ValueError:
        return default


def _env_float(name: str, default: float, *, minimum: float = 0.1) -> float:
    raw = os.environ.get(name)
    if not raw or not raw.strip():
        return default
    try:
        return max(minimum, float(raw))
    except ValueError:
        return default


def _env_list(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.environ.get(name)
    if not raw or not raw.strip():
        return default
    items = tuple(item.strip().lower() for item in raw.split(",") if item.strip())
    return items or default


@dataclass(frozen=True)
class Settings:
    """Immutable settings object handed to every layer of the app."""

    transformer_model: str = "hamzab/roberta-fake-news-classification"
    enable_transformer: bool = True
    enable_legacy: bool = True
    enable_web_check: bool = True
    offline: bool = False

    ai_model: str = "Hello-SimpleAI/chatgpt-detector-roberta"
    enable_ai_check: bool = True
    enable_ai_transformer: bool = True

    max_content_chars: int = 20_000
    max_model_chars: int = 1_500
    max_upload_bytes: int = 2_000_000

    url_timeout: float = 10.0
    web_result_count: int = 8
    web_min_similarity: float = 0.25
    cache_ttl_seconds: int = 900

    allow_private_urls: bool = False

    host: str = "127.0.0.1"
    port: int = 5000
    debug: bool = False

    trusted_sources: tuple[str, ...] = field(default=DEFAULT_TRUSTED_SOURCES)
    fact_checkers: tuple[str, ...] = field(default=DEFAULT_FACT_CHECKERS)

    @classmethod
    def from_env(cls) -> Settings:
        """Build settings from ``FND_*`` environment variables."""
        return cls(
            transformer_model=_env_str(
                "FND_TRANSFORMER_MODEL", "hamzab/roberta-fake-news-classification"
            ),
            enable_transformer=_env_bool("FND_ENABLE_TRANSFORMER", True),
            enable_legacy=_env_bool("FND_ENABLE_LEGACY", True),
            enable_web_check=_env_bool("FND_ENABLE_WEB_CHECK", True),
            offline=_env_bool("FND_OFFLINE", False),
            ai_model=_env_str(
                "FND_AI_MODEL", "Hello-SimpleAI/chatgpt-detector-roberta"
            ),
            enable_ai_check=_env_bool("FND_ENABLE_AI_CHECK", True),
            enable_ai_transformer=_env_bool("FND_ENABLE_AI_TRANSFORMER", True),
            max_content_chars=_env_int("FND_MAX_CONTENT_CHARS", 20_000, minimum=200),
            max_model_chars=_env_int("FND_MAX_MODEL_CHARS", 1_500, minimum=100),
            max_upload_bytes=_env_int("FND_MAX_UPLOAD_BYTES", 2_000_000, minimum=10_000),
            url_timeout=_env_float("FND_URL_TIMEOUT", 10.0),
            web_result_count=_env_int("FND_WEB_RESULT_COUNT", 8, minimum=1),
            cache_ttl_seconds=_env_int("FND_CACHE_TTL", 900, minimum=0),
            allow_private_urls=_env_bool("FND_ALLOW_PRIVATE_URLS", False),
            host=_env_str("FND_HOST", "127.0.0.1"),
            port=_env_int("FND_PORT", 5000),
            debug=_env_bool("FND_DEBUG", False),
            trusted_sources=_env_list("FND_TRUSTED_SOURCES", DEFAULT_TRUSTED_SOURCES),
            fact_checkers=_env_list("FND_FACT_CHECKERS", DEFAULT_FACT_CHECKERS),
        )

    @property
    def web_enabled(self) -> bool:
        """True when live verification may run."""
        return self.enable_web_check and not self.offline
