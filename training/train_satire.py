#!/usr/bin/env python3
"""Train the compact satire classifier used by fnd/satire.py.

Data:
  * News Headlines Dataset for Sarcasm Detection (The Onion vs HuffPost),
    Rishabh Misra, CC BY 4.0, 28,619 headlines:
    https://github.com/rishabhmisra/News-Headlines-Dataset-For-Sarcasm-Detection
  * A small curated Indian-context set (data/satire_train_extra.jsonl).

The script does a stratified train/validation/test split of the headline
dataset, chooses the decision threshold on validation (high precision to avoid
flagging real news), and evaluates once on the test split and once on the
separate held-out set (benchmark/heldout.jsonl, never used in training).

It exports a pure-Python JSON.gz model (no scikit-learn needed at runtime) to
models/satire_model.json.gz and metrics to models/satire_metrics.json.

Run:
    pip install -r requirements-ml.txt
    python training/train_satire.py --extra data/satire_train_extra.jsonl \\
        --heldout benchmark/heldout.jsonl
"""

from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

DATASET_URL = (
    "https://raw.githubusercontent.com/rishabhmisra/"
    "News-Headlines-Dataset-For-Sarcasm-Detection/master/"
    "Sarcasm_Headlines_Dataset.json"
)
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "models" / "satire_model.json.gz"
DEFAULT_METRICS = ROOT / "models" / "satire_metrics.json"


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _load_headlines(path: str, cache: Path) -> list[tuple[str, int]]:
    source = Path(path)
    if not source.exists():
        if cache.exists():
            source = cache
        else:
            import requests  # noqa: PLC0415

            print(f"Downloading {path} ...")
            response = requests.get(path, timeout=60)
            response.raise_for_status()
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(response.content)
            source = cache
    items: list[tuple[str, int]] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        headline = str(row.get("headline", "")).strip()
        if headline:
            items.append((headline, int(row.get("is_sarcastic", 0))))
    return items


def _metrics(y_true: list[int], probs: list[float], threshold: float) -> dict:
    tp = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 1 and p >= threshold)
    tn = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 0 and p < threshold)
    fp = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 0 and p >= threshold)
    fn = sum(1 for y, p in zip(y_true, probs, strict=False) if y == 1 and p < threshold)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, len(y_true))
    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "total": len(y_true),
        "threshold": round(threshold, 3),
    }


def _choose_threshold(
    y_true: list[int],
    probs: list[float],
    curated_true: list[int] | None = None,
    curated_probs: list[float] | None = None,
) -> float:
    """Pick a threshold on validation data only (never on the held-out set)."""
    best = (-1.0, 0.5)
    for step in range(5, 91):
        threshold = step / 100.0
        row = _metrics(y_true, probs, threshold)
        # A satire flag should be reliable: real news must not be called
        # satire often. Keep the precision floor high and let recall follow.
        if row["precision"] < 0.82:
            continue
        score = 0.7 * row["f1"]
        if curated_true and curated_probs:
            curated = _metrics(curated_true, curated_probs, threshold)
            if curated["precision"] < 0.90:
                continue
            score += 0.3 * curated["f1"]
        elif row["precision"] < 0.90:
            continue
        if score > best[0]:
            best = (score, threshold)
    return best[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=DATASET_URL, help="URL or path to headline JSONL")
    parser.add_argument(
        "--cache", default=str(ROOT / "data" / "sarcasm_headlines.jsonl"),
        help="Where to cache the downloaded dataset",
    )
    parser.add_argument(
        "--extra", default=str(ROOT / "data" / "satire_train_extra.jsonl"),
        help="Curated training examples (JSONL with text and label)",
    )
    parser.add_argument(
        "--heldout", default=str(ROOT / "benchmark" / "heldout.jsonl"),
        help="Separate held-out set (never used in training)",
    )
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--metrics-out", default=str(DEFAULT_METRICS))
    parser.add_argument("--features", type=int, default=15000)
    parser.add_argument("--curated-weight", type=int, default=15)
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.1,
        help="L2 regularization strength (alpha = 1 / C); chosen on validation",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: PLC0415
    from sklearn.linear_model import LogisticRegression  # noqa: PLC0415
    from sklearn.metrics import roc_auc_score  # noqa: PLC0415
    from sklearn.model_selection import train_test_split  # noqa: PLC0415

    items = _load_headlines(args.dataset, Path(args.cache))
    texts = [text for text, _ in items]
    labels = [label for _, label in items]
    x_train, x_rest, y_train, y_rest = train_test_split(
        texts, labels, test_size=0.2, random_state=args.seed, stratify=labels
    )
    x_val, x_test, y_val, y_test = train_test_split(
        x_rest, y_rest, test_size=0.5, random_state=args.seed, stratify=y_rest
    )

    extra_text: list[str] = []
    extra_labels: list[int] = []
    curated_val_text: list[str] = []
    curated_val_labels: list[int] = []
    extra_path = Path(args.extra)
    if extra_path.exists():
        extra = _read_jsonl(extra_path)
        all_extra_text: list[str] = []
        all_extra_labels: list[int] = []
        for row in extra:
            text = str(row.get("text") or "").strip()
            if not text:
                continue
            all_extra_text.append(text)
            all_extra_labels.append(int(row.get("label", 0)))
        # Hold out a stratified slice of the curated set for validation only.
        if len(all_extra_labels) >= 10 and len(set(all_extra_labels)) == 2:
            (
                extra_text,
                curated_val_text,
                extra_labels,
                curated_val_labels,
            ) = train_test_split(
                all_extra_text,
                all_extra_labels,
                test_size=0.2,
                random_state=args.seed,
                stratify=all_extra_labels,
            )
        else:
            extra_text, extra_labels = all_extra_text, all_extra_labels
        # Repeat the small in-domain set so it is not drowned by 20k headlines.
        weight = max(1, args.curated_weight)
        x_train = x_train + extra_text * weight
        y_train = y_train + extra_labels * weight

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=3,
        max_features=args.features,
        sublinear_tf=True,
    )
    x_train_vec = vectorizer.fit_transform(x_train)
    alpha = max(1e-4, args.alpha)
    try:
        # scikit-learn 1.10+ prefers alpha = 1 / C.
        model = LogisticRegression(
            max_iter=1000, alpha=alpha, random_state=args.seed, class_weight="balanced"
        )
    except TypeError:  # older scikit-learn
        model = LogisticRegression(
            max_iter=1000, C=1.0 / alpha, random_state=args.seed, class_weight="balanced"
        )
    model.fit(x_train_vec, y_train)

    val_probs = [float(p) for p in model.predict_proba(vectorizer.transform(x_val))[:, 1]]
    test_probs = [float(p) for p in model.predict_proba(vectorizer.transform(x_test))[:, 1]]
    curated_probs = (
        [float(p) for p in model.predict_proba(vectorizer.transform(curated_val_text))[:, 1]]
        if curated_val_text
        else []
    )
    threshold = _choose_threshold(y_val, val_probs, curated_val_labels, curated_probs)
    validation = _metrics(y_val, val_probs, threshold)
    curated_validation = (
        _metrics(curated_val_labels, curated_probs, threshold) if curated_probs else None
    )
    test_metrics = _metrics(y_test, test_probs, threshold)
    test_metrics["roc_auc"] = round(float(roc_auc_score(y_test, test_probs)), 4)

    heldout_metrics = None
    heldout_path = Path(args.heldout)
    if heldout_path.exists():
        heldout = _read_jsonl(heldout_path)
        h_text = [str(row["text"]) for row in heldout]
        h_labels = [1 if row.get("category") == "satire" else 0 for row in heldout]
        h_probs = [
            float(p) for p in model.predict_proba(vectorizer.transform(h_text))[:, 1]
        ]
        heldout_metrics = _metrics(h_labels, h_probs, threshold)
        heldout_metrics["roc_auc"] = round(float(roc_auc_score(h_labels, h_probs)), 4)

    # Export a compact pure-Python model: every vocabulary token stores idf and coef.
    idf = vectorizer.idf_
    coef = model.coef_[0]
    intercept = float(model.intercept_[0])
    features: dict[str, list[float]] = {}
    for token, index in vectorizer.vocabulary_.items():
        features[token] = [round(float(idf[index]), 5), round(float(coef[index]), 5)]
    payload = {
        "version": 1,
        "threshold": round(threshold, 3),
        "intercept": round(intercept, 5),
        "features": features,
        "token_pattern": r"(?u)\b\w\w+\b",
        "ngram_range": [1, 2],
        "sublinear_tf": True,
        "meta": {
            "base_dataset": "News Headlines Dataset for Sarcasm Detection (CC BY 4.0)",
            "headline_train_rows": len(x_train),
            "headline_val_rows": len(x_val),
            "headline_test_rows": len(x_test),
            "curated_train_rows": len(extra_text),
            "curated_val_rows": len(curated_val_text),
            "curated_weight": weight,
            "alpha": alpha,
            "vocabulary_size": len(features),
            "seed": args.seed,
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8") as handle:
        json.dump(payload, handle, separators=(",", ":"))

    summary = {
        "trained_with": "scikit-learn TfidfVectorizer(1,2 grams) + LogisticRegression",
        "threshold_chosen_on_validation": round(threshold, 3),
        "validation": validation,
        "curated_validation": curated_validation,
        "headline_test": test_metrics,
        "heldout_domain_test": heldout_metrics,
        "model_path": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
        "model_bytes": out.stat().st_size,
    }
    metrics_path = Path(args.metrics_out)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
