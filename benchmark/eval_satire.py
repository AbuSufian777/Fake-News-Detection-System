#!/usr/bin/env python3
"""Evaluate satire detection on the separate held-out set.

Compares three versions on ``benchmark/heldout.jsonl`` (never used in
training):

1. generic heuristic only (no benchmark-specific cues, no model)
2. trained satire classifier only
3. combined System 1 satire gate (generic heuristic + classifier)

Writes ``benchmark/SATIRE.md``. Run after editing the model or heuristic:

    python benchmark/eval_satire.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fnd.decision import HeuristicSystemOne  # noqa: E402
from fnd.satire import SatireClassifier  # noqa: E402

HELDOUT = ROOT / "benchmark" / "heldout.jsonl"
REPORT = ROOT / "benchmark" / "SATIRE.md"


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _scores(y_true: list[int], probs: list[float], threshold: float) -> dict:
    tp = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 1 and p >= threshold)
    tn = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 0 and p < threshold)
    fp = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 0 and p >= threshold)
    fn = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 1 and p < threshold)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, len(y_true))
    return {
        "accuracy": round(accuracy, 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "total": len(y_true),
    }


def _run(rows: list[dict], *, use_heuristic: bool, use_classifier: bool) -> list[dict]:
    predictor = SatireClassifier()
    heuristic = HeuristicSystemOne(classifier=None)
    results = []
    for row in rows:
        text = row["text"]
        heuristic_hit = heuristic.classify_content(text).content_type == "satire_parody"
        prob = predictor.probability(text) or 0.0
        classifier_hit = prob >= predictor.threshold()
        combined_hit = (
            (use_heuristic and heuristic_hit) or (use_classifier and classifier_hit)
        )
        results.append(
            {
                "id": row["id"],
                "kind": row.get("kind", ""),
                "expected_satire": row.get("category") == "satire",
                "heuristic_hit": heuristic_hit,
                "classifier_probability": prob,
                "classifier_hit": classifier_hit,
                "combined_hit": combined_hit,
            }
        )
    return results


def _metrics_from_hits(results: list[dict], key: str) -> dict:
    probs = [
        1.0 if row[key] else 0.0
        for row in results
    ]
    y_true = [1 if row["expected_satire"] else 0 for row in results]
    return _scores(y_true, probs, 0.5)


def main() -> int:
    rows = _read(HELDOUT)
    classifier = SatireClassifier()
    if not classifier.available:
        raise SystemExit("Satire model is missing. Run training/train_satire.py first.")
    results = _run(rows, use_heuristic=True, use_classifier=True)
    variants = {
        "Generic heuristic only": "heuristic_hit",
        "Trained classifier only": "classifier_hit",
        "Combined gate (heuristic + classifier)": "combined_hit",
    }
    metrics = {name: _metrics_from_hits(results, key) for name, key in variants.items()}

    extra_path = ROOT / "data" / "satire_train_extra.jsonl"
    extra_count = len(_read(extra_path)) if extra_path.exists() else 0
    lines = [
        "# Satire held-out evaluation",
        "",
        "Dataset: `benchmark/heldout.jsonl` (12 satire, 6 news-style, 6 hoax/rumor-style).",
        "These 24 items were written for this repository and are **not** used in training",
        "or threshold selection.",
        "The classifier is trained on the open CC BY 4.0 News Headlines Dataset for",
        "Sarcasm Detection (The Onion vs HuffPost) plus",
        f"{extra_count} curated training examples in `data/satire_train_extra.jsonl`.",
        "",
        f"Decision threshold: **{classifier.threshold():.3f}**.",
        "",
        "## Summary",
        "",
        "| Variant | Accuracy | Precision | Recall | F1 | TP | TN | FP | FN |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, row in metrics.items():
        lines.append(
            f"| {name} | {row['accuracy']:.3f} | {row['precision']:.3f} | "
            f"{row['recall']:.3f} | {row['f1']:.3f} | {row['tp']} | {row['tn']} | "
            f"{row['fp']} | {row['fn']} |"
        )
    lines.extend(
        [
            "",
            "Positive class = satire. Precision is the share of items flagged as satire",
            "that really are satire. Recall is the share of satire items that were caught.",
            "A high precision matters more here: flagging real news as satire hides a",
            "real story, while a missed satire still goes through the normal check.",
            "",
            "## Per-item results",
            "",
            "| ID | Kind | Expected | Heuristic | Classifier P(satire) | Classifier | Combined |",
            "| --- | --- | --- | --- | ---: | --- | --- |",
        ]
    )
    for row in results:
        lines.append(
            f"| {row['id']} | {row['kind']} | "
            f"{'Satire' if row['expected_satire'] else 'Not satire'} | "
            f"{'satire' if row['heuristic_hit'] else '-'} | "
            f"{row['classifier_probability']:.3f} | "
            f"{'satire' if row['classifier_hit'] else '-'} | "
            f"{'satire' if row['combined_hit'] else '-'} |"
        )
    lines.extend(
        [
            "",
            "## Limits",
            "",
            "- This is a small 24-item held-out set. It checks this change; it is not",
            "  a general accuracy claim.",
            "- The Onion/HuffPost test split is a larger external check; see",
            "  `models/satire_metrics.json` for validation, headline test and held-out metrics.",
            "- Satire classification is a style signal. A satirical post can still",
            "  contain a false claim, and a serious report can quote a joke.",
            "",
        ]
    )
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    print(f"Wrote {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
