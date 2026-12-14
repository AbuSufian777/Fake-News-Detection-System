"""RoBERTa classifier stage.

The model is loaded on first use, not at import time. That keeps start-up fast
and lets the app run without ``torch`` installed (the stage is then skipped
with a clear log line).
"""

from __future__ import annotations

import logging
import threading

from .text_utils import truncate_sentences

logger = logging.getLogger(__name__)

# Labels published in the model config: {"0": "FAKE", "1": "TRUE"}.
LABEL_MAP: dict[str, str] = {
    "FAKE": "Fake",
    "FALSE": "Fake",
    "MISLEADING": "Fake",
    "LABEL_0": "Fake",
    "TRUE": "Real",
    "REAL": "Real",
    "LABEL_1": "Real",
}


class ModelUnavailable(RuntimeError):
    """Raised when the transformer cannot be loaded or used."""


class TransformerClassifier:
    """Thin wrapper around a Hugging Face text-classification pipeline."""

    def __init__(
        self,
        model_name: str = "hamzab/roberta-fake-news-classification",
        *,
        max_chars: int = 1_500,
        pipeline_factory=None,
    ) -> None:
        self.model_name = model_name
        self.max_chars = max_chars
        self._pipeline = None
        self._factory = pipeline_factory
        self._lock = threading.Lock()
        self._load_error: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self._pipeline is not None

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def load(self) -> None:
        """Load the pipeline once. Safe to call from several threads."""
        if self._pipeline is not None:
            return
        with self._lock:
            if self._pipeline is not None:
                return
            factory = self._factory
            if factory is None:
                try:
                    from transformers import pipeline as factory  # noqa: PLC0415
                except Exception as exc:  # noqa: BLE001 - optional dependency
                    self._load_error = f"transformers is not installed: {exc}"
                    raise ModelUnavailable(self._load_error) from exc
            try:
                logger.info("Loading transformer model %s", self.model_name)
                self._pipeline = factory(
                    "text-classification",
                    model=self.model_name,
                    truncation=True,
                    max_length=512,
                )
            except Exception as exc:  # noqa: BLE001 - bad id, no cache, no disk
                self._load_error = f"model {self.model_name} could not be loaded: {exc}"
                raise ModelUnavailable(self._load_error) from exc
            logger.info("Transformer model ready")

    def predict(self, text: str) -> tuple[str, float]:
        """Return ``(verdict, confidence_percent)`` for a piece of text."""
        self.load()
        if self._pipeline is None:  # pragma: no cover - defensive
            raise ModelUnavailable("The model is not loaded.")

        cleaned = truncate_sentences(text, self.max_chars)
        if len(cleaned) < 20:
            raise ModelUnavailable("Not enough text for the model.")

        try:
            output = self._pipeline(cleaned)
        except Exception as exc:  # noqa: BLE001 - inference errors must not crash
            raise ModelUnavailable(f"inference failed: {exc}") from exc

        if isinstance(output, list):
            if not output:
                raise ModelUnavailable("The model returned no label.")
            top = output[0]
        else:  # pragma: no cover - some versions return a dict for single input
            top = output

        raw_label = str(top.get("label", "")).upper()
        score = float(top.get("score", 0.0))
        verdict = LABEL_MAP.get(raw_label)
        if verdict is None:
            raise ModelUnavailable(f"unknown model label {raw_label!r}")

        return verdict, round(score * 100.0, 1)
