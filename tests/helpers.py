"""Test doubles shared by the test modules."""

from __future__ import annotations


class FakeModel:
    """Stand-in for the transformer and the legacy model."""

    def __init__(self, label: str = "Real", confidence: float = 88.0, error: str = "") -> None:
        self.label = label
        self.confidence = confidence
        self.error = error
        self.calls: list[str] = []
        self.is_loaded = True

    def predict(self, text: str) -> tuple[str, float]:
        self.calls.append(text)
        if self.error:
            raise RuntimeError(self.error)
        return self.label, self.confidence
