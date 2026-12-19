"""Atomic claim extraction and check-worthiness scoring.

Long articles contain context, quotes and filler. Searching the first two
sentences often fails. This module splits text into sentences, scores each one
for check-worthiness, and builds a short search query for each claim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .text_utils import normalize_whitespace, similarity

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")

_OPINION_START_RE = re.compile(
    r"^(i think|i believe|in my opinion|we should|they should|it seems|maybe|perhaps|"
    r"honestly|clearly|obviously)\b",
    re.IGNORECASE,
)
_FILLER_RE = re.compile(
    r"^(hi|hello|dear|thanks|thank you|please|subscribe|click here|read more|"
    r"follow us|share this|advertisement|photo:|image:|caption:)\b",
    re.IGNORECASE,
)
_FACTUAL_CUES_RE = re.compile(
    r"\b(announced|announces|confirmed|confirms|approved|passed|launched|reported|"
    r"reports|said|says|claimed|claims|denied|denies|arrested|banned|signed|"
    r"raised|cut|won|lost|died|killed|found|study|survey|report|official|"
    r"government|ministry|police|court|election|vaccine|research|data|percent|"
    r"crore|lakh|billion|million|rupees|dollars|today|yesterday|monday|tuesday|"
    r"wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)
_QUESTION_RE = re.compile(r"\?$")
_NUMBER_RE = re.compile(r"\b\d[\d,.]*%?\b")


@dataclass(frozen=True)
class Claim:
    """One checkable sentence and its search query."""

    index: int
    text: str
    score: float  # 0..1 check-worthiness
    query: str

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "text": self.text,
            "score": round(self.score, 3),
            "query": self.query,
        }


def split_sentences(text: str) -> list[str]:
    """Split on sentence punctuation while keeping short titles usable."""
    cleaned = normalize_whitespace(text)
    if not cleaned:
        return []
    parts = [part.strip() for part in _SENTENCE_SPLIT_RE.split(cleaned) if part.strip()]
    return parts or [cleaned]


def check_worthiness(sentence: str) -> float:
    """Return a 0..1 score for how useful this sentence is as a claim."""
    cleaned = normalize_whitespace(sentence)
    if len(cleaned) < 20:
        return 0.0
    words = _WORD_RE.findall(cleaned)
    if len(words) < 4:
        return 0.0

    score = 0.15
    if _QUESTION_RE.search(cleaned):
        score -= 0.15
    if _FILLER_RE.search(cleaned):
        score -= 0.35
    if _OPINION_START_RE.search(cleaned):
        score -= 0.2

    factual_hits = len(_FACTUAL_CUES_RE.findall(cleaned))
    score += min(0.45, 0.15 * factual_hits)
    if _NUMBER_RE.search(cleaned):
        score += 0.15
    if any(word[:1].isupper() for word in words[1:]):
        score += 0.1
    if 6 <= len(words) <= 45:
        score += 0.1
    elif len(words) > 70:
        score -= 0.15

    return round(max(0.0, min(1.0, score)), 3)


def build_query(claim: str, max_words: int = 28, max_chars: int = 200) -> str:
    """Turn one claim into a short search query."""
    cleaned = normalize_whitespace(claim)
    cleaned = cleaned.strip("\"'“”‘’")
    words = cleaned.split()
    return " ".join(words[:max_words])[:max_chars].strip()


def extract_claims(
    text: str,
    *,
    max_claims: int = 5,
    min_score: float = 0.2,
) -> list[Claim]:
    """Return the most check-worthy claims in article order."""
    sentences = split_sentences(text)
    scored = []
    for index, sentence in enumerate(sentences):
        score = check_worthiness(sentence)
        if score >= min_score and len(build_query(sentence)) >= 20:
            scored.append((score, index, sentence))

    # Keep the highest scores, then restore article order.
    top = sorted(scored, key=lambda item: (-item[0], item[1]))[: max(1, max_claims)]
    top.sort(key=lambda item: item[1])
    return [
        Claim(index=index, text=sentence, score=score, query=build_query(sentence))
        for score, index, sentence in top
    ]


def best_claim(text: str) -> Claim | None:
    claims = extract_claims(text, max_claims=1)
    return claims[0] if claims else None


def claim_overlap(claim: str, passage: str) -> float:
    """How much a passage talks about the same claim (0..1)."""
    if not claim or not passage:
        return 0.0
    ratio = similarity(claim, passage)
    claim_words = {word.lower() for word in _WORD_RE.findall(claim) if len(word) > 3}
    passage_words = {word.lower() for word in _WORD_RE.findall(passage) if len(word) > 3}
    if not claim_words or not passage_words:
        return ratio
    overlap = len(claim_words & passage_words) / len(claim_words)
    return max(ratio, min(1.0, overlap))
