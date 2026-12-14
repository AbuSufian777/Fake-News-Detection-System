"""Article download and extraction, with a guard against unsafe URLs.

A public deployment must never fetch ``http://127.0.0.1``, cloud metadata
endpoints or any other internal host on behalf of a user. ``validate_url``
rejects those targets before a request is made.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

Resolver = Callable[[str], Iterable[str]]


class UnsafeURLError(ValueError):
    """Raised when a URL is malformed or points at an internal address."""


@dataclass(frozen=True)
class ArticleContent:
    """Text pulled from a news page."""

    url: str
    title: str
    text: str
    authors: tuple[str, ...] = ()
    publish_date: str = ""

    @property
    def full_text(self) -> str:
        if self.title and self.text:
            return f"{self.title}. {self.text}"
        return self.title or self.text


def _default_resolver(host: str) -> list[str]:
    """Resolve a hostname to every IP address it points at."""
    infos = socket.getaddrinfo(host, None)
    addresses = []
    for info in infos:
        address = info[4][0]
        if address not in addresses:
            addresses.append(address)
    return addresses


def _is_blocked_address(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_url(
    url: str,
    *,
    allow_private: bool = False,
    resolver: Resolver | None = None,
) -> str:
    """Return the URL when it is safe to fetch, else raise ``UnsafeURLError``.

    ``resolver`` is injectable so tests never touch the network.
    """
    candidate = (url or "").strip()
    if not candidate:
        raise UnsafeURLError("No URL was given.")
    if "://" not in candidate:
        candidate = "https://" + candidate

    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise UnsafeURLError("Only http and https URLs are supported.")
    if not parsed.hostname:
        raise UnsafeURLError("The URL has no host name.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with embedded credentials are rejected.")

    host = parsed.hostname.strip().lower().rstrip(".")
    if host == "localhost" and not allow_private:
        raise UnsafeURLError("Local addresses are not allowed.")

    if allow_private:
        return candidate

    try:
        addresses = list((resolver or _default_resolver)(host))
    except OSError as exc:
        raise UnsafeURLError(f"The host name could not be resolved: {exc}") from exc

    if not addresses:
        raise UnsafeURLError("The host name could not be resolved.")

    for address in addresses:
        if _is_blocked_address(address):
            raise UnsafeURLError("The URL points at a private or reserved address.")
    return candidate


def scrape_url(
    url: str,
    *,
    timeout: float = 10.0,
    allow_private: bool = False,
    resolver: Resolver | None = None,
) -> ArticleContent | None:
    """Download a page and return its readable text, or ``None`` on failure."""
    try:
        safe_url = validate_url(url, allow_private=allow_private, resolver=resolver)
    except UnsafeURLError as exc:
        logger.warning("Rejected URL %r: %s", url, exc)
        return None

    try:
        from newspaper import Article, Config
    except Exception as exc:  # noqa: BLE001 - optional dependency
        logger.error("newspaper3k is not installed, cannot scrape URLs: %s", exc)
        return None

    config = Config()
    config.browser_user_agent = USER_AGENT
    config.request_timeout = timeout
    config.fetch_images = False

    try:
        article = Article(safe_url, config=config)
        article.download()
        article.parse()
    except Exception as exc:  # noqa: BLE001 - network and parser errors are expected
        logger.warning("Could not scrape %s: %s", safe_url, exc)
        return None

    title = (article.title or "").strip()
    text = (article.text or "").strip()
    if not title and not text:
        logger.warning("Scraped page had no usable text: %s", safe_url)
        return None

    publish_date = ""
    if article.publish_date:
        publish_date = article.publish_date.strftime("%Y-%m-%d")

    return ArticleContent(
        url=safe_url,
        title=title,
        text=text,
        authors=tuple(article.authors or ()),
        publish_date=publish_date,
    )
