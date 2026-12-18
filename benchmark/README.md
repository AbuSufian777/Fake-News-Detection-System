# Benchmark

A small, honest test of the 3-stage detector on 50 items: 20 real news items,
20 viral hoaxes (many in Indian English / WhatsApp-forward style) and 10
satire pieces.

- `dataset.jsonl`: the 50 items. Each line has `id`, `category`, `expected`,
  `origin`, `source_url` and `text`.
- `run_benchmark.py`: runs every item through each stage separately and then
  through the full pipeline. Writes `results.json` and `REPORT.md`.
- `REPORT.md`: the latest result table, including the places where RoBERTa was
  100% confident and wrong.

## Run it

```bash
pip install -r requirements-ml.txt

# The TF-IDF fallback needs model.pkl and vector.pkl (both are gitignored).
# Download the sample training data and create them:
curl -sL https://huggingface.co/datasets/GonzaloA/fake_news/resolve/main/train.csv -o data/gonzalo_train.csv
python - <<'PY'
import pandas as pd
df = pd.read_csv("data/gonzalo_train.csv", sep=";")[["title", "text", "label"]]
df["text"] = (df["title"].fillna("") + ". " + df["text"].fillna("")).str.strip()
sample = df.groupby("label", group_keys=False).sample(n=3000, random_state=42)[["text", "label"]]
sample.to_csv("data/news.csv", index=False)
PY
python train.py --data data/news.csv

# Run all three stages (needs internet for the live web check)
python benchmark/run_benchmark.py

# Or skip the live web check
python benchmark/run_benchmark.py --skip-web
```

The RoBERTa model (~500 MB) and the optional AI-text model are cached by
Hugging Face after the first download.

## How the dataset was built

- **Real (20)**: RSS titles and summaries collected on 2026-12-18 from BBC
  News, NPR, The Guardian, Al Jazeera, The Hindu and NDTV. The source URL of
  each item is in `dataset.jsonl`.
- **Hoax (20)**: text written for this benchmark from recurring, publicly
  debunked WhatsApp forwards and viral claims. Many are in Indian English
  style. They are not private messages copied from anyone's phone.
- **Satire (10)**: original text written in the style of The Onion, Faking
  News and The Beaverton.

## Scoring

- Real: hit when the stage says `Real`.
- Hoax: hit when the stage says `Fake`.
- Satire: hit when the stage does **not** say `Fake`. Satire is not a factual
  claim; this rule measures false "misinformation" flags.
- No answer (`None`) is a miss for Real and Hoax.

## Honest limits

Fifty items is a small sample. The live web stage depends on search results
on the day of the run. The TF-IDF model was trained on only 6,000 rows of a
public dataset. Use this benchmark to find failure modes, not to claim a
general accuracy number.
