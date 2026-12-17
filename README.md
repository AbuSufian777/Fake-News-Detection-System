# Fake News Detection System

Check a news article for signs of misinformation, with or without an internet connection.

Paste a link or some text. The app first looks for real coverage of the same story on trusted outlets and fact-checking sites. If that gives no answer, a RoBERTa language model reads the wording itself. If that is unavailable, a small TF-IDF model gives a last answer. Every verdict shows which step decided, how sure it is, and the pages that were used as evidence.

[![CI](https://github.com/rdxhemadri/Fake-News-Detection-System/actions/workflows/ci.yml/badge.svg)](https://github.com/rdxhemadri/Fake-News-Detection-System/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

---

## Screenshots

| Start page | Result page |
| --- | --- |
| ![Start page](docs/screenshot-home.png) | ![Result page](docs/screenshot-result.png) |

Both screenshots come from a real run of this code: a BBC News article was scraped, the RoBERTa model answered, and the page shows the stages that ran.

## Contents

- [Why this project](#why-this-project)
- [How it works](#how-it-works)
- [A verified run](#a-verified-run)
- [Quick start](#quick-start)
- [Run offline](#run-offline)
- [Configuration](#configuration)
- [HTTP API](#http-api)
- [Train the fallback model](#train-the-fallback-model)
- [Docker](#docker)
- [Project layout](#project-layout)
- [Tests](#tests)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## Why this project

Most "fake news detector" demos have one model and one number. They do not say why they decided, and they break as soon as the network is down or the model is missing. This project keeps three independent checks and tells you which one answered:

| Stage | What it does | Needs internet |
| --- | --- | --- |
| 1. Live web check | Searches fact-checkers and trusted outlets for the same story | Yes |
| 2. RoBERTa model | Classifies the text with `hamzab/roberta-fake-news-classification` | Only for the first download |
| 3. TF-IDF fallback | A small scikit-learn model trained on your own CSV | No |

The result page shows the evidence links and a short trail of the stages that ran. Confidence is reported as the model score, not as a made-up precision value.

## How it works

```
Browser
  |  POST /predict  (URL or text)
  v
fnd.app  ->  fnd.scraper        validate URL (SSRF guard), extract article text
         ->  fnd.detector
                |-- 1. fnd.web_check    evidence from the web  ->  verdict
                |-- 2. fnd.transformer  RoBERTa               ->  verdict
                |-- 3. fnd.legacy       TF-IDF fallback       ->  verdict
                v
        verdict: label, confidence, reason, method, evidence, trail
```

Rules that keep the output honest:

- A stage only wins when it has a clear answer. Unclear search results pass to the next stage.
- A stage that fails is logged and skipped. It never stops the request.
- With no internet the app still works: the web stage is skipped and the model answers.
- The text is cut on a sentence boundary before it goes to the model, not in the middle of a word.

## A verified run

These results come from this repository, not from a mock. The machine had `requirements-ml.txt` installed, then the app ran on `127.0.0.1`.

Text about a central bank rate decision, sent to `/api/predict`:

```json
{"label": "Real", "confidence": 100.0, "method": "RoBERTa deep learning",
 "trail": [{"stage": "web", "status": "miss", "detail": "no matching coverage found"},
           {"stage": "transformer", "status": "hit", "detail": "Real at 100.0%"}]}
```

A sensational "miracle cure" text, sent to the same route:

```json
{"label": "Fake", "confidence": 100.0, "method": "RoBERTa deep learning"}
```

A live BBC News article (`https://www.bbc.co.uk/news/articles/cm04w2vdw7d0o`), sent as a URL:

```json
{"label": "Real", "confidence": 100.0, "method": "RoBERTa deep learning"}
```

The URL run took 6.7 seconds, including the download of the page and the search for coverage. The first run after install took about 2 minutes because the model had to be downloaded (about 500 MB).

The model reports 100% on clear-cut text. That is the model score, not a tested accuracy. Read [Limitations](#limitations).

## Quick start

You need Python 3.10 or newer. Python 3.10 - 3.12 is best, because PyTorch wheels for newer versions arrive later.

```bash
git clone https://github.com/rdxhemadri/Fake-News-Detection-System.git
cd Fake-News-Detection-System

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements-ml.txt  # add the language model
python app.py
```

Open <http://127.0.0.1:5000>.

The RoBERTa model (about 500 MB) downloads on the first analysis and is cached after that. To load it at start-up instead, call it once after launch, or pre-download it:

```bash
python -c "from transformers import pipeline; pipeline('text-classification', model='hamzab/roberta-fake-news-classification')"
```

If you only want the light install (no PyTorch), use `pip install -r requirements.txt`. The app starts, and the language stages report `off` in the health check.

## Run offline

Set `FND_OFFLINE=true` to skip every network call:

```bash
FND_OFFLINE=true python app.py
```

- The web check is disabled.
- The RoBERTa model works from the local Hugging Face cache.
- If the model is not cached, the TF-IDF fallback answers.

To make a machine fully independent, put the model into the cache once while online and ship the cache with the app (`HF_HOME` points at it).

## Configuration

Every setting is an environment variable with a safe default. Copy `.env.example` to `.env` and edit it, or export the variables.

| Variable | Default | Meaning |
| --- | --- | --- |
| `FND_TRANSFORMER_MODEL` | `hamzab/roberta-fake-news-classification` | Hugging Face model id |
| `FND_ENABLE_TRANSFORMER` | `true` | Turn the language model on or off |
| `FND_ENABLE_LEGACY` | `true` | Turn the TF-IDF fallback on or off |
| `FND_ENABLE_WEB_CHECK` | `true` | Turn the live web check on or off |
| `FND_OFFLINE` | `false` | Force offline mode |
| `FND_MAX_CONTENT_CHARS` | `20000` | Text kept from a long article |
| `FND_MAX_MODEL_CHARS` | `1500` | Text sent to the model |
| `FND_MAX_UPLOAD_BYTES` | `2000000` | Largest accepted request |
| `FND_URL_TIMEOUT` | `10` | Seconds to wait for a news page |
| `FND_WEB_RESULT_COUNT` | `8` | Search results per check |
| `FND_CACHE_TTL` | `900` | Seconds a web result stays cached |
| `FND_ALLOW_PRIVATE_URLS` | `false` | Allow localhost and private IPs (never on a public server) |
| `FND_HOST` / `FND_PORT` | `127.0.0.1` / `5000` | Bind address |
| `FND_DEBUG` | `false` | Flask debug mode; keep off in production |
| `FND_TRUSTED_SOURCES` | see `fnd/config.py` | Comma-separated list of trusted domains |
| `FND_FACT_CHECKERS` | see `fnd/config.py` | Comma-separated list of fact-checkers |

## HTTP API

The form posts to `/predict`. For scripts and other services, use `/api/predict`:

```bash
curl -s http://127.0.0.1:5000/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"text": "The central bank raised the interest rate by 25 basis points on Thursday."}'
```

```json
{
  "label": "Real",
  "confidence": 96.4,
  "reason": "The language model found wording and structure that are typical of factual reporting.",
  "method": "RoBERTa deep learning",
  "evidence": [],
  "trail": [
    {"stage": "web", "status": "miss", "detail": "no matching coverage found"},
    {"stage": "transformer", "status": "hit", "detail": "Real at 96.4%"}
  ],
  "truncated": false
}
```

Send `{"url": "https://..."}` instead of `text` to analyse a page.

Status codes: `200` verdict returned, `422` bad input or unreadable URL, `413` body too large, `404` unknown route, `500` internal error.

`GET /health` returns the state of each engine:

```json
{
  "status": "ok",
  "version": "2.0.0",
  "offline_mode": false,
  "engines": {"web": "ready", "transformer": "lazy", "legacy": "missing"}
}
```

`status` is `degraded` with HTTP 503 when no engine can answer.

## Train the fallback model

The TF-IDF fallback needs `model.pkl` and `vector.pkl`. Earlier versions of this repository used those files but never published them, so the stage always failed. Create them from a CSV with `text` and `label` columns (`1` = fake, `0` = real):

```bash
pip install -r requirements-ml.txt
python train.py --data data/news.csv --download-nltk
```

The script writes `model.pkl`, `vector.pkl` and `metrics.json`, prints the accuracy and the F1 score, and reloads the files through the app code path as a last check.

Training and inference use the same `legacy_preprocess` function, so the results match. Keep the pickle files out of git; they are in `.gitignore`.

## Docker

```bash
docker build -t fake-news-detector .
docker run --rm -p 8000:8000 -e FND_DEBUG=false fake-news-detector
```

`gunicorn` is part of `requirements.txt`, so the image starts without extra steps. The container runs one Gunicorn worker, because the model lives in memory once per process. It has a health check on `/health`.

## Project layout

```
app.py                  entry point for `python app.py` and Gunicorn
train.py                trains the TF-IDF fallback
fnd/
  config.py             settings from environment variables
  text_utils.py         cleaning, similarity, sentence-aware truncation
  scraper.py            URL safety check and article extraction
  web_check.py          trusted sources, fact-checkers, result cache
  transformer.py        RoBERTa stage, loaded on first use
  legacy.py             TF-IDF stage
  detector.py           pipeline, verdict object, engine status
  app.py                Flask app factory and routes
templates/              index, result and error pages
static/                 shared CSS and JavaScript
docs/                   screenshots used by this README
tests/                  pytest suite, no network and no torch needed
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The suite runs without an internet connection and without PyTorch: the model and the search function are replaced by test doubles. It covers the URL guard, the search scoring, the stage order and every route.

```bash
ruff check .        # style
pytest --cov=fnd    # coverage
```

## Limitations

Be honest about what this tool cannot do:

- **Domain, not truth.** The model was trained on one English dataset (`clmentbisaillon/fake-and-real-news-dataset`). It picks up style, not facts, and its accuracy on that dataset does not carry over to new domains, other languages or satire.
- **The web check is keyword matching.** A trusted outlet writing about a false claim can look like support for it. Read the evidence links.
- **Search quality is limited** by the search backend, rate limits and the wording of the first two sentences.
- **Not a verdict.** Treat the output as a hint and a starting point for reading. Nothing here replaces a human fact-checker.
- **Single process.** The result cache lives in memory, so two worker processes do not share it.

## Roadmap

Ideas that would help most, roughly in order:

- [ ] Add a claim-extraction step so the search uses the main claim, not the opening sentences
- [ ] Cross-encoder re-ranking of the search results instead of `SequenceMatcher`
- [ ] More languages (mDeBERTa or XLM-R) and a language detector
- [ ] Persist the result cache in Redis so several workers can share it
- [ ] Add a small labelled test set and report precision and recall on it
- [ ] Rate limit `/api/predict` and add an API key option
- [ ] Show the strongest tokens that moved the TF-IDF decision, as an explanation

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. For a security problem, follow [SECURITY.md](SECURITY.md) and do not open a public issue.

## Sponsor this project

Fake News Detection System is free and open source under the MIT License, with no paid tier or locked features.

If this tool saves your team time or you want to support open misinformation research, evaluation datasets, and multilingual support, 
you can sponsor development via the **Sponsor** button at the top of this repository. 
Organizations that need a formal invoice or fiscal-host receipt can open an issue to coordinate sponsorship.

## License

MIT, see [LICENSE](LICENSE).

The RoBERTa model and the training dataset have their own licenses. Check them before commercial use.
