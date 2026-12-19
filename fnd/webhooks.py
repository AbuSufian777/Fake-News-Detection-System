"""Optional webhook notification, with open-source self-hosted options first.

Set ``FND_WEBHOOK_URL`` to post a short summary after each check. The JSON body
has both ``text`` and ``content`` keys, so it works with free and open-source
chat servers (Mattermost, Rocket.Chat, Zulip bridge) and with hosted services
you already use. ``FND_SLACK_WEBHOOK_URL`` still works as an alias.

The call is best-effort and never changes the verdict or status code.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def send_webhook(
    webhook_url: str,
    text: str,
    *,
    title: str = "Fake News Detection System",
    timeout: float = 4.0,
) -> bool:
    if not webhook_url:
        return False
    try:
        import requests  # noqa: PLC0415

        response = requests.post(
            webhook_url,
            json={"text": text, "content": text, "title": title},
            timeout=timeout,
        )
        response.raise_for_status()
        return True
    except Exception as exc:  # noqa: BLE001
        logger.info("Webhook notification failed: %s", exc)
        return False


def send_slack(webhook_url: str, text: str, *, timeout: float = 4.0) -> bool:
    """Backward-compatible alias for a Slack-style incoming webhook."""
    return send_webhook(webhook_url, text, timeout=timeout)


def verdict_summary(verdict: dict) -> str:
    label = verdict.get("label", "Unknown")
    confidence = verdict.get("confidence", 0)
    method = verdict.get("method", "")
    reason = str(verdict.get("reason", ""))[:240]
    content_type = verdict.get("content_type")
    extra = f" | type: {content_type}" if content_type else ""
    return f"Fake News Detection System: {label} ({confidence}%) via {method}{extra}. {reason}"


def notify_verdict(settings, verdict: dict) -> bool:
    url = getattr(settings, "webhook_url", "") or getattr(settings, "slack_webhook_url", "")
    if not url:
        return False
    return send_webhook(url, verdict_summary(verdict))
