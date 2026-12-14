"""Train the TF-IDF fallback model.

The published repository referred to ``model.pkl`` and ``vector.pkl`` but never
shipped them, so the fallback stage could not work. This script creates both
files from a CSV.

Expected CSV columns: ``text`` and ``label`` (label ``1`` = fake, ``0`` = real).
The Kaggle "Fake and Real News" dataset works after you merge Fake.csv and
True.csv and add the label column.

Usage::

    python train.py --data data/news.csv --output-dir .
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

from fnd.text_utils import legacy_preprocess


def load_dataset(path: Path):
    try:
        import pandas as pd
    except ImportError:
        sys.exit("pandas is required to train the model: pip install -r requirements-ml.txt")

    frame = pd.read_csv(path)
    for column in ("text", "label"):
        if column not in frame.columns:
            sys.exit(f"Column {column!r} is missing from {path}")

    frame = frame.dropna(subset=["text", "label"])
    frame["label"] = frame["label"].astype(int)
    if not set(frame["label"].unique()) <= {0, 1}:
        sys.exit("The label column must contain 0 (real) and 1 (fake).")
    return frame


def train(frame, output_dir: Path, test_size: float, seed: int) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, classification_report, f1_score
    from sklearn.model_selection import train_test_split

    print(f"Preprocessing {len(frame)} rows")
    texts = [legacy_preprocess(text) for text in frame["text"].astype(str)]
    labels = frame["label"].tolist()

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=test_size, random_state=seed, stratify=labels
    )

    vectorizer = TfidfVectorizer(max_features=50_000, ngram_range=(1, 2))
    x_train_vector = vectorizer.fit_transform(x_train)
    x_test_vector = vectorizer.transform(x_test)

    model = LogisticRegression(max_iter=1_000, C=1.0, n_jobs=-1)
    model.fit(x_train_vector, y_train)

    predictions = model.predict(x_test_vector)
    metrics = {
        "rows": len(frame),
        "test_rows": len(y_test),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "f1_macro": round(float(f1_score(y_test, predictions, average="macro")), 4),
        "report": classification_report(
            y_test, predictions, target_names=["real", "fake"], digits=4
        ),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "model.pkl").open("wb") as handle:
        pickle.dump(model, handle)
    with (output_dir / "vector.pkl").open("wb") as handle:
        pickle.dump(vectorizer, handle)
    with (output_dir / "metrics.json").open("w", encoding="utf-8") as handle:
        json.dump({k: v for k, v in metrics.items() if k != "report"}, handle, indent=2)

    return metrics


def sanity_check(output_dir: Path) -> None:
    """Reload the artifacts through the app code path."""
    from fnd.legacy import LegacyClassifier

    classifier = LegacyClassifier(output_dir / "model.pkl", output_dir / "vector.pkl")
    label, confidence = classifier.predict(
        "The parliament passed the budget after a long debate on Tuesday."
    )
    print(f"Reload check: {label} at {confidence}%")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Train the TF-IDF fallback model.")
    parser.add_argument("--data", type=Path, required=True, help="CSV with text and label")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="Where to write the pickles")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--download-nltk",
        action="store_true",
        help="Download the NLTK corpora used by the preprocessing step",
    )
    args = parser.parse_args(argv)

    if args.download_nltk:
        import nltk

        nltk.download("stopwords")
        nltk.download("wordnet")

    frame = load_dataset(args.data)
    metrics = train(frame, args.output_dir, args.test_size, args.seed)
    print(f"Accuracy: {metrics['accuracy']}  F1: {metrics['f1_macro']}")
    print(metrics["report"])
    sanity_check(args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
