"""Live cross-referencing against trusted outlets and fact-checking sites.

The stage only returns a verdict when the evidence is clear. Ambiguous search
results return ``None`` so the language model gets the final say.
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from .config import Settings
from .text_utils import normalize_whitespace, similarity

logger = logging.getLogger(__name__)

FACT_CHECK_WORDS: tuple[str, ...] = (
    "false",
    "fake",
    "hoax",
    "debunked",
    "misleading",
    "misinformation",
    "satire",
    "no evidence",
)

# A search result must share enough wording with the article to count as
# evidence. Titles of unrelated stories never reach this score.
SEARCH_CALLABLE = Callable[[str, int], Sequence[dict]]


@dataclass(frozen=True)
class Evidence:
    """One page that supports or contradicts the claim."""

    source: str
    url: str
    stance: str  # "supports" | "contradicts"
    title: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "source": self.source,
            "url": self.url,
            "stance": self.stance,
            "title": self.title,
        }


@dataclass
class WebResult:
    """Outcome of the live check."""

    label: str
    confidence: float
    reason: str
    evidence: list[Evidence] = field(default_factory=list)


class TTLCache:
    """Small in-memory cache so repeated checks do not hammer the search API."""

    def __init__(self, ttl_seconds: int, max_entries: int = 256) -> None:
        self.ttl = max(0, ttl_seconds)
        self.max_entries = max_entries
        self._store: dict[str, tuple[float, object]] = {}

    def get(self, key: str):
        if self.ttl <= 0:
            return None
        entry = self._store.get(key)
        if not entry:
            return None
        stored_at, value = entry
        if time.monotonic() - stored_at > self.ttl:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value) -> None:
        if self.ttl <= 0:
            return
        if len(self._store) >= self.max_entries:
            oldest = min(self._store, key=lambda k: self._store[k][0])
            self._store.pop(oldest, None)
        self._store[key] = (time.monotonic(), value)

    def clear(self) -> None:
        self._store.clear()


def _domain(url: str) -> str:
    try:
        host = url.split("//", 1)[1].split("/", 1)[0]
    except IndexError:
        return ""
    return host.lower().removeprefix("www.").split(":")[0]


def _matches(domain: str, candidates: Sequence[str]) -> bool:
    return any(domain == item or domain.endswith("." + item) for item in candidates)


def default_search(query: str, max_results: int) -> list[dict]:
    """Run a web search with ``ddgs``. Returns [] when the package is missing."""
    try:
        from ddgs import DDGS
    except Exception as exc:  # noqa: BLE001 - optional dependency
        logger.error("ddgs is not installed, live check disabled: %s", exc)
        return []

    try:
        return list(DDGS().text(query, max_results=max_results) or [])
    except Exception as exc:  # noqa: BLE001 - network failures are expected offline
        logger.info("Web search failed (probably offline): %s", exc)
        return []


class WebChecker:
    """Cross-reference an article against the open web."""

    def __init__(
        self,
        settings: Settings,
        *,
        search: SEARCH_CALLABLE | None = None,
        cache: TTLCache | None = None,
    ) -> None:
        self.settings = settings
        self.search = search or default_search
        self.cache = cache or TTLCache(settings.cache_ttl_seconds)

    def check(self, text: str) -> WebResult | None:
        """Return a verdict backed by evidence, or ``None`` when unclear."""
        query = self._build_query(text)
        if not query:
            return None

        key = hashlib.sha256(query.encode("utf-8")).hexdigest()
        cached = self.cache.get(key)
        if cached is not None:
            return cached  # type: ignore[return-value]

        try:
            results = list(self.search(query, self.settings.web_result_count))
        except Exception as exc:  # noqa: BLE001 - never break the pipeline
            logger.info("Web check error: %s", exc)
            return None

        if not results:
            return None

        outcome = self._score(query, results)
        self.cache.set(key, outcome)
        return outcome

    def _build_query(self, text: str) -> str:
        cleaned = normalize_whitespace(text)
        if len(cleaned) < 20:
            return ""
        # The first sentences carry the claim; a long query hurts search quality.
        words = cleaned.split()
        return " ".join(words[:28])[:200]

    def _score(self, query: str, results: Sequence[dict]) -> WebResult | None:
        supporting: list[Evidence] = []
        contradicting: list[Evidence] = []

        for result in results:
            url = str(result.get("href") or result.get("url") or "").strip()
            title = normalize_whitespace(str(result.get("title") or ""))
            snippet = normalize_whitespace(str(result.get("body") or ""))
            if not url or not (title or snippet):
                continue

            # Only keep results that talk about the same story.
            if similarity(query, title) < self.settings.web_min_similarity:
                continue

            domain = _domain(url)
            if not domain:
                continue

            if _matches(domain, self.settings.fact_checkers):
                blob = f"{title} {snippet}".lower()
                if any(word in blob for word in FACT_CHECK_WORDS):
                    contradicting.append(
                        Evidence(domain, url, "contradicts", title)
                    )
            elif _matches(domain, self.settings.trusted_sources):
                supporting.append(Evidence(domain, url, "supports", title))

        return self._decide(supporting, contradicting)

    def _decide(
        self, supporting: Sequence[Evidence], contradicting: Sequence[Evidence]
    ) -> WebResult | None:
        support_score = len(supporting) * 2
        contradict_score = len(contradicting) * 4

        if contradict_score == 0 and support_score == 0:
            return None

        if contradict_score > support_score:
            confidence = min(95.0, 78.0 + 5.0 * len(contradicting))
            names = ", ".join(sorted({item.source for item in contradicting})[:3])
            return WebResult(
                label="Fake",
                confidence=round(confidence, 1),
                reason=f"Fact-checkers ({names}) have published a correction about this claim.",
                evidence=list(contradicting)[:5],
            )

        if support_score > contradict_score:
            confidence = min(93.0, 70.0 + 4.0 * len(supporting))
            names = ", ".join(sorted({item.source for item in supporting})[:3])
            return WebResult(
                label="Real",
                confidence=round(confidence, 1),
                reason=f"Several trusted outlets ({names}) report the same story.",
                evidence=list(supporting)[:5],
            )

        return None
