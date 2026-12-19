"""Optional local NLI model for evidence stance.

The gatekeeper uses a small offline heuristic by default. When a local model is
available, this module gives a better supports / contradicts / unrelated stance
for each evidence passage. It runs fully offline after the first download and
needs no API key.

Default model: ``cross-encoder/nli-deberta-v3-xsmall`` (Apache-2.0, about 70M
parameters) through a Hugging Face zero-shot pipeline. You can set any local NLI
or zero-shot model with ``FND_NLI_MODEL``.
"""

from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)

_LABELS = (
    "supports the claim",
    "contradicts the claim",
    "does not mention the claim",
)
_TEMPLATE = "This evidence {}."


class LocalNLI:
    """Lazy local NLI stance scorer with a safe fallback on any failure."""

    def __init__(self, model_name: str = "cross-encoder/nli-deberta-v3-xsmall") -> None:
        self.model_name = model_name
        self.name = f"Local NLI ({model_name})"
        self._pipeline = None
        self._failed = False
        self._lock = threading.Lock()

    def _load(self):
        if self._pipeline is not None:
            return self._pipeline
        if self._failed:
            return None
        with self._lock:
            if self._pipeline is not None:
                return self._pipeline
            try:
                from transformers import pipeline  # noqa: PLC0415 - optional

                self._pipeline = pipeline(
                    "zero-shot-classification",
                    model=self.model_name,
                )
            except Exception as exc:  # noqa: BLE001 - missing model or torch
                logger.info("Local NLI model unavailable: %s", exc)
                self._failed = True
                return None
        return self._pipeline

    def stance(self, claim: str, passage: str) -> tuple[str, float] | None:
        """Return ``(stance, confidence)`` or ``None`` when the model cannot run."""
        cleaned_claim = (claim or "").strip()
        cleaned_passage = (passage or "").strip()
        if not cleaned_claim or not cleaned_passage:
            return None
        model = self._load()
        if model is None:
            return None
        try:
            output = model(
                cleaned_passage[:2_000],
                candidate_labels=list(_LABELS),
                hypothesis_template=_TEMPLATE,
                multi_label=False,
            )
        except Exception as exc:  # noqa: BLE001 - never break a check
            logger.info("Local NLI scoring failed: %s", exc)
            return None

        labels = output.get("labels") if isinstance(output, dict) else None
        scores = output.get("scores") if isinstance(output, dict) else None
        if not labels or not scores:
            return None
        best_label = str(labels[0]).lower()
        best_score = float(scores[0])
        if best_label.startswith("contradict"):
            return "refutes_debunks", best_score
        if best_label.startswith("supports"):
            return "supports", best_score
        return "unrelated", best_score
