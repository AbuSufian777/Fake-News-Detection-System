#!/usr/bin/env python3
"""Fine-tune a small Hugging Face encoder for a text classification task.

This is a small, dependency-light recipe for fake/real, AI-text or clickbait
classifiers. It runs on a free Colab/Kaggle GPU or on a CPU with a small model
and a small dataset.

Example (free Colab/Kaggle T4):

    pip install -r requirements-ml.txt
    python training/finetune_encoder.py \\
        --data data/train.csv --text-column text --label-column label \\
        --model distilroberta-base --output training/out/fake-news \\
        --epochs 2 --batch-size 8

The CSV needs a text column and a label column. Common labels such as
fake/real, ai/human, clickbait/non-clickbait, 0/1 are mapped automatically.
Then point the app at the saved folder (absolute path is safer):

    export FND_TRANSFORMER_MODEL=/full/path/to/training/out/fake-news

See training/README.md for free GPU options, datasets and licenses.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path


def _read_rows(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix in {".jsonl", ".json"}:
        text = path.read_text(encoding="utf-8")
        if suffix == ".jsonl":
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        data = json.loads(text)
        return data if isinstance(data, list) else data.get("data", [])
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


_POSITIVE = {"fake", "ai", "ai_generated", "ai-generated", "clickbait", "1", "true", "yes"}
_NEGATIVE = {"real", "human", "not_clickbait", "not-clickbait", "non_clickbait", "0", "false", "no"}


def _to_label(raw: str) -> int:
    value = str(raw).strip().lower()
    if value in _POSITIVE:
        return 1
    if value in _NEGATIVE:
        return 0
    raise ValueError(f"unknown label {raw!r}; map it to 0/1 in your CSV")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="CSV, JSONL or JSON dataset")
    parser.add_argument("--text-column", default="text")
    parser.add_argument("--label-column", default="label")
    parser.add_argument("--model", default="distilroberta-base")
    parser.add_argument("--output", default="training/out/model")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--max-samples", type=int, default=0, help="0 means all rows")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    import torch  # noqa: PLC0415 - optional ML dependency
    from torch.utils.data import DataLoader, Dataset  # noqa: PLC0415
    from transformers import (  # noqa: PLC0415
        AutoModelForSequenceClassification,
        AutoTokenizer,
    )

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    rows = _read_rows(Path(args.data))
    examples = []
    for row in rows:
        text = str(row.get(args.text_column) or "").strip()
        raw_label = row.get(args.label_column)
        if not text or raw_label in (None, ""):
            continue
        try:
            label = _to_label(raw_label)
        except ValueError:
            continue
        examples.append((text, label))
    if not examples:
        raise SystemExit("No usable rows. Check --text-column and --label-column.")
    random.shuffle(examples)
    if args.max_samples and len(examples) > args.max_samples:
        examples = examples[: args.max_samples]
    split = max(1, int(len(examples) * 0.9))
    train_rows, eval_rows = examples[:split], examples[split:] or examples[:1]

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(args.model, num_labels=2)

    class Encoded(Dataset):
        def __init__(self, items):
            encoded = tokenizer(
                [item[0] for item in items],
                truncation=True,
                padding=True,
                max_length=args.max_length,
                return_tensors="pt",
            )
            self.encoded = encoded
            self.labels = torch.tensor([item[1] for item in items], dtype=torch.long)

        def __len__(self):
            return len(self.labels)

        def __getitem__(self, index):
            item = {key: value[index] for key, value in self.encoded.items()}
            item["labels"] = self.labels[index]
            return item

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    train_loader = DataLoader(
        Encoded(train_rows), batch_size=args.batch_size, shuffle=True
    )

    model.train()
    for epoch in range(max(1, args.epochs)):
        total_loss = 0.0
        for batch in train_loader:
            batch = {key: value.to(device) for key, value in batch.items()}
            optimizer.zero_grad()
            loss = model(**batch).loss
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())
        average = total_loss / max(1, len(train_loader))
        print(f"epoch {epoch + 1}/{args.epochs} loss {average:.4f}")

    model.eval()
    correct = 0
    with torch.no_grad():
        eval_loader = DataLoader(Encoded(eval_rows), batch_size=args.batch_size)
        for batch in eval_loader:
            labels = batch.pop("labels")
            logits = model(**{key: value.to(device) for key, value in batch.items()}).logits
            predictions = logits.argmax(dim=-1).cpu()
            correct += int((predictions == labels).sum().item())
    accuracy = correct / max(1, len(eval_rows))
    print(f"holdout accuracy: {accuracy:.3f} on {len(eval_rows)} rows")

    target = Path(args.output)
    target.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(target)
    tokenizer.save_pretrained(target)
    (target / "training_summary.json").write_text(
        json.dumps(
            {
                "base_model": args.model,
                "train_rows": len(train_rows),
                "eval_rows": len(eval_rows),
                "holdout_accuracy": round(accuracy, 4),
                "labels": {"0": "negative/real/human", "1": "positive/fake/ai/clickbait"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"saved model to {target.resolve()}")
    print(f"try: export FND_TRANSFORMER_MODEL={target.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
