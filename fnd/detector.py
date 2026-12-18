"""The decision pipeline.

Stage order:

1. Live web check - real evidence from fact-checkers and trusted outlets.
2. RoBERTa - language-model judgement of the text itself.
3. Legacy TF-IDF model - last resort when the transformer is unavailable.

A separate AI-generated text check runs on every input. It reports its own
``ai_generated`` field and never changes the Fake/Real verdict.

Each stage adds a line to ``Verdict.trail`` so the UI can show what actually
ran instead of hiding the reasoning.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from .ai_detect import AIDetector, HeuristicAIDetector
from .config import Settings
from .legacy import LegacyClassifier
from .text_utils import normalize_whitespace
from .transformer import TransformerClassifier
from .web_check import WebChecker, WebResult

logger = logging.getLogger(__name__)

WEB_REASON = "Live web verification"


class SupportsPredict(Protocol):
    def predict(self, text: str) -> tuple[str, float]:  # pragma: no cover - protocol
        ...


@dataclass(frozen=True)
class TrailStep:
    """One stage attempt, for the "how did we get here" panel."""

    stage: str
    status: str  # "hit" | "miss" | "skipped" | "error" | "info"
    detail: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"stage": self.stage, "status": self.status, "detail": self.detail}


@dataclass(frozen=True)
class Verdict:
    """The result of one analysis."""

    label: str  # "Fake" | "Real" | "Unknown"
    confidence: float  # 0..100
    reason: str
    method: str
    evidence: tuple[dict[str, str], ...] = ()
    trail: tuple[dict[str, str], ...] = ()
    truncated: bool = False
    ai_generated: dict | None = None

    @property
    def is_error(self) -> bool:
        return self.label not in {"Fake", "Real"}

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "confidence": self.confidence,
            "reason": self.reason,
            "method": self.method,
            "evidence": list(self.evidence),
            "trail": list(self.trail),
            "truncated": self.truncated,
            "ai_generated": self.ai_generated,
        }


class Detector:
    """Run the stages in order and return the first clear verdict."""

    def __init__(
        self,
        settings: Settings,
        *,
        transformer: SupportsPredict | None = None,
        legacy: SupportsPredict | None = None,
        web_checker: Callable[[str], WebResult | None] | None = None,
        ai_detector: AIDetector | None = None,
    ) -> None:
        self.settings = settings
        self.transformer = transformer
        self.legacy = legacy
        self.web_checker = web_checker
        if ai_detector is not None:
            self.ai_detector = ai_detector
        elif settings.enable_ai_check:
            self.ai_detector = HeuristicAIDetector()
        else:
            self.ai_detector = None

    @classmethod
    def from_settings(cls, settings: Settings, base_dir=None) -> Detector:
        """Build a detector with the real backends wired up."""
        from pathlib import Path

        root = Path(base_dir) if base_dir else Path(__file__).resolve().parent.parent

        transformer = None
        if settings.enable_transformer:
            transformer = TransformerClassifier(
                settings.transformer_model, max_chars=settings.max_model_chars
            )

        legacy = None
        if settings.enable_legacy:
            legacy = LegacyClassifier(root / "model.pkl", root / "vector.pkl")

        web_checker = None
        if settings.web_enabled:
            web_checker = WebChecker(settings).check

        ai_detector = None
        if settings.enable_ai_check:
            ai_detector = AIDetector.from_settings(settings)

        return cls(
            settings,
            transformer=transformer,
            legacy=legacy,
            web_checker=web_checker,
            ai_detector=ai_detector,
        )

    def engine_status(self) -> dict[str, str]:
        """Describe each backend for ``/health`` and the UI badge."""
        status: dict[str, str] = {}

        if self.web_checker is None:
            status["web"] = "disabled" if self.settings.offline else "off"
        else:
            status["web"] = "ready"

        status["transformer"] = self._backend_status(self.transformer)
        status["legacy"] = self._backend_status(self.legacy)

        if self.ai_detector is None:
            status["ai"] = "off"
        elif getattr(self.ai_detector, "transformer", None) is not None and not self.ai_detector.transformer.is_loaded:
            status["ai"] = "lazy"
        else:
            status["ai"] = "ready"
        return status

    @staticmethod
    def _backend_status(backend) -> str:
        if backend is None:
            return "off"

        loaded = Detector._read_flag(backend, "is_loaded", default=None)
        if loaded is True:
            return "ready"

        available = Detector._read_flag(backend, "available", default=None)
        if available is False:
            return "missing"
        return "lazy"

    @staticmethod
    def _read_flag(backend, name: str, default: bool | None) -> bool | None:
        """Read a flag that may be a plain attribute, a property or a method."""
        value = getattr(backend, name, None)
        if value is None:
            return default
        if callable(value):
            try:
                return bool(value())
            except Exception:  # noqa: BLE001 - a status probe must not raise
                return default
        return bool(value)

    def analyze(self, text: str) -> Verdict:
        """Analyse raw text and never raise for a normal failure."""
        trail: list[TrailStep] = []
        cleaned = normalize_whitespace(text)
        if len(cleaned) < 40:
            return Verdict(
                label="Error",
                confidence=0.0,
                reason="The text is too short to analyse. Add at least a few sentences.",
                method="Input check",
                trail=(TrailStep("input", "error", "text shorter than 40 characters").to_dict(),),
            )

        truncated = len(cleaned) > self.settings.max_content_chars
        content = cleaned[: self.settings.max_content_chars]

        # Runs on every input and stays separate from the Fake/Real verdict.
        ai = self._run_ai(content, trail)

        web = self._run_web(content, trail)
        if web is not None:
            return self._finish(web, trail, truncated, ai)

        model = self._run_model(content, trail)
        if model is not None:
            return self._finish(model, trail, truncated, ai)

        return Verdict(
            label="Unknown",
            confidence=0.0,
            reason=(
                "No engine could produce a result. Start the app with the transformer "
                "model available, or allow the live web check."
            ),
            method="No verdict",
            trail=tuple(step.to_dict() for step in trail),
            truncated=truncated,
            ai_generated=ai,
        )

    # -- stages ---------------------------------------------------------

    def _run_ai(self, text: str, trail: list[TrailStep]) -> dict | None:
        if self.ai_detector is None:
            trail.append(TrailStep("ai", "skipped", "AI-text check disabled"))
            return None

        try:
            result = self.ai_detector.analyze(text)
        except Exception as exc:  # noqa: BLE001 - an auxiliary stage must not break the run
            logger.warning("AI-text check failed: %s", exc)
            trail.append(TrailStep("ai", "error", str(exc)))
            return None

        trail.append(
            TrailStep(
                "ai",
                "info",
                f"{result.label} (AI likelihood {result.ai_probability}%, {result.method})",
            )
        )
        return result.to_dict()

    def _run_web(self, text: str, trail: list[TrailStep]) -> Verdict | None:
        if self.web_checker is None:
            trail.append(TrailStep("web", "skipped", "live check disabled"))
            return None

        try:
            result = self.web_checker(text)
        except Exception as exc:  # noqa: BLE001 - a stage must never break the run
            logger.warning("Web check stage failed: %s", exc)
            trail.append(TrailStep("web", "error", str(exc)))
            return None

        if result is None:
            trail.append(TrailStep("web", "miss", "no matching coverage found"))
            return None

        trail.append(
            TrailStep("web", "hit", f"{len(result.evidence)} supporting pages")
        )
        return Verdict(
            label=result.label,
            confidence=result.confidence,
            reason=result.reason,
            method=WEB_REASON,
            evidence=tuple(item.to_dict() for item in result.evidence),
        )

    def _run_model(self, text: str, trail: list[TrailStep]) -> Verdict | None:
        for name, backend in (
            ("transformer", self.transformer),
            ("legacy", self.legacy),
        ):
            if backend is None:
                trail.append(TrailStep(name, "skipped", "backend disabled"))
                continue
            try:
                label, confidence = backend.predict(text)
            except Exception as exc:  # noqa: BLE001 - try the next backend
                logger.info("%s stage unavailable: %s", name, exc)
                trail.append(TrailStep(name, "error", str(exc)))
                continue

            trail.append(TrailStep(name, "hit", f"{label} at {confidence}%"))
            reason = (
                "The language model found wording and structure that are typical of "
                "misinformation."
                if label == "Fake"
                else "The language model found wording and structure that are typical of "
                "factual reporting."
            )
            method = (
                "RoBERTa deep learning" if name == "transformer" else "TF-IDF fallback"
            )
            return Verdict(
                label=label,
                confidence=confidence,
                reason=reason,
                method=method,
            )

        return None

    @staticmethod
    def _finish(
        result: Verdict,
        trail: list[TrailStep],
        truncated: bool,
        ai: dict | None = None,
    ) -> Verdict:
        return Verdict(
            label=result.label,
            confidence=result.confidence,
            reason=result.reason,
            method=result.method,
            evidence=result.evidence,
            trail=tuple(step.to_dict() for step in trail),
            truncated=truncated,
            ai_generated=ai,
        )
