"""Optional System 2 agent escalation.

The agent runs only when the fast pipeline is uncertain or sources conflict.
The free default is a local open-source model through Ollama at
``http://127.0.0.1:11434/v1`` (model ``qwen3``). Any OpenAI-compatible chat
completions endpoint also works through ``FND_AGENT_ENDPOINT``,
``FND_AGENT_MODEL`` and the optional BYOK ``FND_AGENT_API_KEY``. With the
feature disabled it stays off, so the app remains offline-safe.
"""

from __future__ import annotations

import json
import logging
import re

logger = logging.getLogger(__name__)

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


class System2Agent:
    """Small client that asks a tool-using LLM for a cited second opinion."""

    def __init__(
        self,
        endpoint: str,
        *,
        model: str = "",
        api_key: str = "",
        timeout: float = 30.0,
    ) -> None:
        self.endpoint = (endpoint or "").strip()
        self.model = model or "qwen3"
        self.api_key = api_key
        self.timeout = timeout

    @property
    def available(self) -> bool:
        return bool(self.endpoint)

    def _chat_url(self) -> str:
        url = self.endpoint.rstrip("/")
        if url.endswith("/chat/completions"):
            return url
        if url.endswith("/v1"):
            return url + "/chat/completions"
        return url + "/v1/chat/completions"

    def _prompt(self, text: str, verdict: dict, evidence: list[dict], claims: list[dict]) -> str:
        evidence_lines = []
        for item in evidence[:8]:
            evidence_lines.append(
                f"- {item.get('source', '')}: {item.get('title', '')} "
                f"[{item.get('stance', '')}] {item.get('url', '')}"
            )
        claim_lines = [f"- {item.get('text', '')}" for item in claims[:8]]
        return (
            "You are a careful fact-checking assistant. Decide whether the claim is Fake, "
            "Real or Unknown. Use only the given text and evidence. Do not invent sources. "
            "Return one JSON object with keys: label, confidence (0-100), reason, citations "
            "(list of URLs from the evidence).\n\n"
            f"First-pass label: {verdict.get('label')} ({verdict.get('confidence')}%)\n"
            f"First-pass reason: {verdict.get('reason')}\n\n"
            "Claims:\n" + ("\n".join(claim_lines) or "- (none)") + "\n\n"
            "Evidence:\n" + ("\n".join(evidence_lines) or "- (none)") + "\n\n"
            f"Text:\n{text[:8_000]}"
        )

    def analyze(
        self,
        text: str,
        verdict: dict,
        *,
        evidence: list[dict] | None = None,
        claims: list[dict] | None = None,
    ) -> dict | None:
        if not self.available:
            return None
        try:
            import requests  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            return None

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": "You return strict JSON only. You never invent evidence.",
                },
                {
                    "role": "user",
                    "content": self._prompt(text, verdict, evidence or [], claims or []),
                },
            ],
        }
        try:
            response = requests.post(
                self._chat_url(), json=payload, headers=headers, timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001 - optional stage
            logger.info("System 2 agent failed: %s", exc)
            return None

        match = _JSON_RE.search(str(content))
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
        label = str(parsed.get("label", "")).strip()
        if label not in {"Fake", "Real", "Unknown", "Satire"}:
            return None
        try:
            confidence = float(parsed.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = 0.0
        citations = parsed.get("citations") if isinstance(parsed.get("citations"), list) else []
        return {
            "label": label,
            "confidence": round(max(0.0, min(100.0, confidence)), 1),
            "reason": str(parsed.get("reason", ""))[:500],
            "citations": [str(item) for item in citations[:8]],
            "method": f"System 2 agent ({self.model})",
        }


def needs_escalation(verdict: dict, settings, *, conflict: bool = False) -> bool:
    """True when the first-pass result is in the configured uncertain band."""
    if not getattr(settings, "enable_agent", False):
        return False
    if conflict:
        return True
    label = str(verdict.get("label", ""))
    if label in {"Error", "Satire"}:
        return False
    try:
        confidence = float(verdict.get("confidence", 0.0)) / 100.0
    except (TypeError, ValueError):
        confidence = 0.0
    if label == "Unknown" or confidence <= 0:
        return True
    low = float(getattr(settings, "agent_uncertain_low", 0.35))
    high = float(getattr(settings, "agent_uncertain_high", 0.75))
    return low <= confidence <= high
