# Fake News Detection System

Check a news article for signs of misinformation and AI-written text, with or without an internet connection.

[![Try it on GitHub Pages](https://img.shields.io/badge/try%20it-GitHub%20Pages-222?logo=githubpages)](https://rdxhemadri.github.io/Fake-News-Detection-System/)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rdxhemadri/Fake-News-Detection-System/blob/main/docs/demo.ipynb)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/rdxhemadri/Fake-News-Detection-System)
[![GitHub release](https://img.shields.io/github/v/release/rdxhemadri/Fake-News-Detection-System?include_prereleases)](https://github.com/rdxhemadri/Fake-News-Detection-System/releases)
[![Docker image](https://img.shields.io/badge/ghcr.io-fake--news--detection--system-2496ED?logo=docker&logoColor=white)](https://github.com/rdxhemadri/Fake-News-Detection-System/pkgs/container/fake-news-detection-system)
[![CI](https://github.com/rdxhemadri/Fake-News-Detection-System/actions/workflows/ci.yml/badge.svg)](https://github.com/rdxhemadri/Fake-News-Detection-System/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

![Demo: paste a news URL and watch the evidence trail fill in](docs/demo.gif)

*Short demo (19 s, recorded from a real run): paste a news URL, watch the evidence and trail fill in, open an evidence link, then paste AI-style text to see the separate AI-text check. Try the [browser demo on GitHub Pages](https://rdxhemadri.github.io/Fake-News-Detection-System/), open the [full pipeline in Colab](https://colab.research.google.com/github/rdxhemadri/Fake-News-Detection-System/blob/main/docs/demo.ipynb), or run the [Docker image](https://github.com/rdxhemadri/Fake-News-Detection-System/pkgs/container/fake-news-detection-system).*

Paste a link or some text. The app first looks for real coverage of the same story on trusted outlets and fact-checking sites. If that gives no answer, a RoBERTa language model reads the wording itself. If that is unavailable, a small TF-IDF model gives a last answer. A separate check also estimates whether the text was written by AI. Every verdict shows which step decided, how sure it is, and the pages that were used as evidence.

---

## Screenshots

| Start page | Result page |
| --- | --- |
| ![Start page](docs/screenshot-home.png) | ![Result page](docs/screenshot-result.png) |

Both screenshots come from a real run of this code: a BBC News article was scraped, the RoBERTa model answered, and the page shows the stages that ran.

## Contents

- [Why this project](#why-this-project)
- [How it works](#how-it-works)
- [AI-generated text check](#ai-generated-text-check)
- [Platform layer](#platform-layer)
- [A verified run](#a-verified-run)
- [Benchmark](#benchmark)
- [Quick start](#quick-start)
- [Try the demo](#try-the-demo)
- [Run offline](#run-offline)
- [Configuration](#configuration)
- [HTTP API](#http-api)
- [Train the fallback model](#train-the-fallback-model)
- [Docker](#docker)
- [Project layout](#project-layout)
- [Tests](#tests)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Deep review](docs/REVIEW.md) · [Free models and training](docs/FREE_MODELS.md) · [Training recipes](training/README.md)
- [Sponsor this project](#sponsor-this-project)
- [Contributing](#contributing)
- [License](#license)

## Why this project

Most "fake news detector" demos have one model and one number. They do not say why they decided, and they break as soon as the network is down or the model is missing. This project keeps three independent checks and tells you which one answered:

| Stage | What it does | Needs internet |
| --- | --- | --- |
| 1. Live web check | Searches fact-checkers and trusted outlets for the same story | Yes |
| 2. RoBERTa model | Classifies the text with `hamzab/roberta-fake-news-classification` | Only for the first download |
| 3. TF-IDF fallback | A small scikit-learn model trained on your own CSV | No |
| Separate AI-text check | Estimates whether the text was written by AI (`AI-generated`, `Human-written` or `Uncertain`) | Only for the first download (model); heuristic works offline |

The result page shows the evidence links and a short trail of the stages that ran. Confidence is reported as the model score, not as a made-up precision value. The AI-text check is a separate label and never changes the Real/Fake verdict.

## How it works

```
Browser
  |  POST /predict  (URL or text)
  v
fnd.app  ->  fnd.scraper        validate URL (SSRF guard), extract article text
         ->  fnd.detector
                |-- fnd.ai_detect      AI-text check (separate field, never changes label)
                |-- 1. fnd.web_check    evidence from the web  ->  verdict
                |-- 2. fnd.transformer  RoBERTa               ->  verdict
                |-- 3. fnd.legacy       TF-IDF fallback       ->  verdict
                v
        verdict: label, confidence, reason, method, evidence, trail, ai_generated
```

Rules that keep the output honest:

- A stage only wins when it has a clear answer. Unclear search results pass to the next stage.
- A stage that fails is logged and skipped. It never stops the request.
- With no internet the app still works: the web stage is skipped and the model answers.
- The text is cut on a sentence boundary before it goes to the model, not in the middle of a word.

## AI-generated text check

Returns a **separate** result so AI writing is never mixed into `Real` / `Fake`:

| Label | Meaning |
| --- | --- |
| `AI-generated` | The text has strong AI-style signals (AI likelihood >= 70%) |
| `Human-written` | The text has strong human-style signals (AI likelihood <= 35%) |
| `Uncertain` | Mixed or weak signals, or the text is too short |

Two backends are used, in order:

1. **Classifier** (`Hello-SimpleAI/chatgpt-detector-roberta`, about 500 MB) through Hugging Face `transformers` when PyTorch is installed.
2. **Stylometric heuristic** (no download, no internet) as the fallback. It measures sentence-length uniformity, formulaic phrases, contractions, informal punctuation and structure.

The result carries `label`, `ai_probability` (0–100), `method`, `reason` and `signals`. It is shown on the result page in its own panel and in the API as `ai_generated`. It never changes the Real/Fake verdict.

```bash
FND_ENABLE_AI_CHECK=false        # turn the whole AI-text check off
FND_ENABLE_AI_TRANSFORMER=false  # use only the offline heuristic
FND_AI_MODEL=Hello-SimpleAI/chatgpt-detector-roberta
```

**Be careful with this output.** AI-text detectors have false positives, especially on edited text, short text and text written by non-native English speakers. The heuristic is only a weak style signal. Treat it as a hint, not proof. See [Limitations](#limitations).

## Platform layer

This release adds a claim-level and provenance layer for newsroom and investigator work. Full setup notes are in [`docs/PLATFORM.md`](docs/PLATFORM.md).

Every feature has a free, keyless, open-source default. Paid or hosted models are optional bring-your-own-key (BYOK). You do not need any paid subscription.

| Feature | What it does | Default |
| --- | --- | --- |
| Claim extraction (`fnd/claims.py`) | Splits text into check-worthy sentences and builds one search query per claim | On |
| System 1 gatekeeper (`fnd/decision.py`) | Classifies content type (news, satire, opinion, rumour, press release), check-worthiness and evidence stance | On (local heuristic); optional local NLI model, open-source Laya/Kev, or BYOK HTTP endpoint |
| Debunk-aware web check (`fnd/web_check.py`) | Searches claims and treats a correction or debunk as contradiction instead of support | On |
| Satire routing | Satire is labelled `Satire`, not forced into `Real` or `Fake` | On |
| Partial AI-text scoring | Adds `ai_span_ratio` and `flagged_spans` to the separate AI-text result | On |
| Clickbait signal (`fnd/clickbait.py`) | Separate sensationalism score for the headline and writing style; never changes Real/Fake | On (heuristic); optional local classifier |
| Provenance (`fnd/provenance.py`) | SHA-256, EXIF/XMP, perceptual hash, C2PA, domain/TLS, keyless fact-check search, open reference lookups and Wayback | Hashes/metadata on; keyless fact-check search on; C2PA optional |
| Domain reputation (`fnd/reputation.py`) | Free keyless CRED-1 lookup: fake, unreliable, mixed, conspiracy, satire or rumor; not listed means unknown | On (does not block checks) |
| Local ClaimReview index (`fnd/factcheck_index.py`) | Offline SQLite FTS5 search over the open ClaimReview feed, built with `scripts/build_factcheck_db.py` | Optional file path |
| Media analysis (`fnd/media.py`) | Image, video and audio hashes, metadata, C2PA and optional detector regions/timestamps | On; ML detector optional |
| Audit bundles (`fnd/audit.py`) | Hash and optional HMAC signature per check, SQLite/PostgreSQL storage, JSON/Markdown export, `/api/audit/<id>` and `/api/audit/<id>/export` | On; secret and storage optional |
| API protection (`fnd/security.py`) | API keys and fixed-window rate limits, memory or Redis | Open by default |
| System 2 escalation (`fnd/agent.py`) | Second opinion only when confidence is uncertain or sources conflict | Off |
| Model brain (`fnd/brain/`) | Connects to any local open-weight model (Ollama, vLLM, llama.cpp, LM Studio) or any hosted provider through your own API key. Adds tool calling, retries, key pools, fallback chain, sessions and a CLI. See [`docs/BRAIN.md`](docs/BRAIN.md) | Local Ollama default when the agent is on |
| Browser extension (`extension/`) | Manifest V3 popup that sends the current page text to `/api/predict` | Load unpacked |

Quick optional setup:

```bash
pip install -r requirements-platform.txt

export FND_API_KEYS="change-me"                 # require X-API-Key on /api/*
export FND_RATE_LIMIT_PER_MINUTE=60
export FND_AUDIT_SECRET="long-random-string"    # sign audit bundles
export FND_AUDIT_SQLITE_PATH="./data/audits.db"
# Free keyless fact-check search is on by default. Optional BYOK:
# export FND_FACT_CHECK_API_KEY="..."           # Google Fact Check Tools API
# Free offline ClaimReview index (build it once with scripts/build_factcheck_db.py):
# export FND_FACTCHECK_INDEX="./data/factcheck.db"
# Free keyless domain reputation (CRED-1) is on by default; set false to skip:
# export FND_ENABLE_DOMAIN_REPUTATION=true
# Optional local clickbait classifier (heuristic is the default):
# export FND_CLICKBAIT_MODEL="ENTUM-AI/distilbert-clickbait-classifier"
# export FND_REDIS_URL=redis://127.0.0.1:6379/0
# export FND_DATABASE_URL=postgresql://fnd:fnd@127.0.0.1:5432/fnd
# export FND_DECISION_PROVIDER=kev              # local open-source Laya/Kev
# export FND_DECISION_ENDPOINT=http://127.0.0.1:8000
# Free local System 2 via Ollama (ollama pull qwen3 first):
# export FND_ENABLE_AGENT=true
# FND_BRAIN_PROVIDER, FND_BRAIN_MODEL and a fallback chain are optional.
# Hosted models need your own key (for example OPENROUTER_API_KEY).
# export FND_WEBHOOK_URL=http://127.0.0.1:8065/hooks/your-id

# Check the model brain:
python -m fnd.brain providers   # local providers first
python -m fnd.brain status      # resolved provider, model and tools
python -m fnd.brain test        # small call to check the connection
```

Upload a media file in the web UI, or use:

```bash
curl -s -X POST http://127.0.0.1:5000/api/analyze-media -F "file=@photo.jpg"
```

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

## Benchmark

We ran 50 items through every stage and the full pipeline: 20 real news items (live RSS titles and summaries from BBC, NPR, The Guardian, Al Jazeera, The Hindu and NDTV, collected 2026-12-18), 20 viral hoaxes (including Indian English and WhatsApp-forward style) and 10 satire pieces. Every result is published, including the misses.

| Stage | Real hits / 20 | Hoax hits / 20 | Satire not flagged Fake / 10 | Total / 50 |
| --- | ---: | ---: | ---: | ---: |
| 1. Live web check | 10/20 | 0/20 | 2/10 | 12/50 |
| 2. RoBERTa | 17/20 | 10/20 | 10/10 | 37/50 |
| 3. TF-IDF fallback | 7/20 | 0/20 | 8/10 | 15/50 |
| Full pipeline | 20/20 | 6/20 | 10/10 | 36/50 |

Scoring: a real item is a hit when the stage says `Real`, a hoax is a hit when it says `Fake`, and a satire piece is a hit when it is **not** flagged `Fake` (it is not a factual claim). No answer counts as a miss for Real and Hoax.

What the table shows:

- **RoBERTa was 100% confident and wrong on 5 hoaxes**: H04 (free TATA laptops), H09 (NASA 26 hours of darkness), H14 (Virat Kohli quits cricket), H16 (Chinese plastic rice) and H18 (Google deleting Gmail). Exact text and full table: [benchmark/REPORT.md](benchmark/REPORT.md).
- **The web stage explains hoaxes too well.** It scores trusted outlets and fact-checkers by word overlap. When a trusted outlet writes about a false claim, it can look like support. On H01 (fake Jio offer), H06 (5G and COVID-19) and H07 (cow urine and COVID-19), the pipeline stopped at the web stage with `Real`. That is why pipeline hoax hits (6/20) are lower than RoBERTa alone (10/20).
- **Satire is not detected as satire.** RoBERTa only has `Real` and `Fake`, and it called all 10 satire pieces `Real`. Do not treat `Real` as "true"; read the text and the sources.
- **The TF-IDF fallback is weak on new data** (7/20 Real, 0/20 Hoax). It was trained on only 6,000 rows of a public dataset and exists only as a last resort.

Run it yourself: `python benchmark/run_benchmark.py` (see [benchmark/README.md](benchmark/README.md)).

## Quick start

You need Python 3.10 or newer. Python 3.10 - 3.12 is best, because PyTorch wheels for newer versions arrive later.

```bash
git clone https://github.com/rdxhemadri/Fake-News-Detection-System.git
cd Fake-News-Detection-System

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements-ml.txt  # add the language model
python app.py                      # or: make run
```

Open <http://127.0.0.1:5000>.

The Makefile has `make run`, `make test`, `make lint` and `make docker`. No token or cloud account is needed.

The RoBERTa model (about 500 MB) downloads on the first analysis and is cached after that. To load it at start-up instead, call it once after launch, or pre-download it:

```bash
python -c "from transformers import pipeline; pipeline('text-classification', model='hamzab/roberta-fake-news-classification')"
```

If you only want the light install (no PyTorch), use `pip install -r requirements.txt`. The app starts, the AI-text check uses its offline heuristic, and the Real/Fake language stages report `off` in the health check.

## Try the demo

Three ways to use the project without paying for hosting:

### 1. GitHub Pages (zero backend)

Open <https://rdxhemadri.github.io/Fake-News-Detection-System/>. The page runs the offline stylometric AI-text heuristic in your browser. Your text stays in the browser. It cannot scrape URLs or run RoBERTa.

The page is served from [`docs/index.html`](docs/index.html) and [`docs/demo.js`](docs/demo.js) on the `main` branch. On a fork, enable it in **Settings -> Pages -> Build and deployment -> Source: Deploy from a branch -> Branch: `main`, folder `/docs`**. The helper `python scripts/set_github_about.py` sets the About homepage to this URL and also tries to enable Pages.

### 2. Google Colab (full pipeline, free CPU)

[Open the notebook in Colab](https://colab.research.google.com/github/rdxhemadri/Fake-News-Detection-System/blob/main/docs/demo.ipynb). It clones this repo, installs `requirements-ml.txt` and runs `fnd.detector` on pasted text or a public URL. The first run downloads both models (about 1 GB in total) and can take a few minutes. Later checks take a few seconds.

### 3. Docker image from GHCR (full pipeline, any machine with Docker)

The workflow [`.github/workflows/docker-publish.yml`](.github/workflows/docker-publish.yml) builds `Dockerfile` and pushes the image to `ghcr.io/rdxhemadri/fake-news-detection-system:latest` on each push to `main` and on `v*` tags.

```bash
docker run --rm -p 5000:5000 ghcr.io/rdxhemadri/fake-news-detection-system:latest
```

Open <http://127.0.0.1:5000>. The first request downloads the model and caches it inside the container. To keep the cache between runs, add `-v fnd-hf-cache:/home/app/.cache/huggingface`.

After the first workflow run, open the package page and set its visibility to **Public** if GitHub created it as private. For a private package, run `docker login ghcr.io` first.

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
| `FND_ENABLE_AI_CHECK` | `true` | Turn the separate AI-text check on or off |
| `FND_ENABLE_AI_TRANSFORMER` | `true` | Use the AI-text classifier; `false` uses only the offline heuristic |
| `FND_AI_MODEL` | `Hello-SimpleAI/chatgpt-detector-roberta` | Hugging Face AI-text model id |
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
| `FND_ENABLE_CLAIMS` / `FND_MAX_CLAIMS` | `true` / `5` | Claim extraction and how many claims to keep |
| `FND_ENABLE_DECISION` | `true` | System 1 gatekeeper (content type, check-worthiness, stance) |
| `FND_DECISION_PROVIDER` | `heuristic` | `heuristic`, `laya`, `kev`, `jev` or `http` |
| `FND_DECISION_ENDPOINT` | empty | HTTP endpoint for the decision provider |
| `FND_DECISION_MODEL` / `FND_DECISION_API_KEY` | empty | Model name and optional BYOK key for a hosted provider |
| `FND_ENABLE_NLI` / `FND_NLI_MODEL` | `false` / `cross-encoder/nli-deberta-v3-xsmall` | Free local NLI stance model; needs `requirements-ml.txt` |
| `FND_ENABLE_PROVENANCE` | `true` | Hashes, metadata, domain and source provenance |
| `FND_ENABLE_C2PA` | `true` | Inspect C2PA manifests when `c2pa-python` is installed |
| `FND_FACT_CHECK_API_KEY` | empty | Optional BYOK Google Fact Check Tools API key; empty uses the free keyless search |
| `FND_FACTCHECK_INDEX` | empty | SQLite index built from the open ClaimReview feed for offline fact-check search |
| `FND_ENABLE_DOMAIN_REPUTATION` | `true` | Free keyless CRED-1 domain reputation lookup |
| `FND_DOMAIN_REPUTATION_URL` / `FND_DOMAIN_REPUTATION_FILE` | CRED-1 raw URL / empty | Remote URL or downloaded local copy of `cred1_compact.json` |
| `FND_ENABLE_CLICKBAIT` / `FND_CLICKBAIT_MODEL` | `true` / empty | Separate clickbait signal; heuristic by default, optional local classifier |
| `FND_ENABLE_EXTERNAL_OSINT` | `false` | OpenAlex, Crossref and Wikidata lookups |
| `FND_ENABLE_MEDIA_CHECK` | `true` | Media upload route and analysis |
| `FND_MEDIA_IMAGE_MODEL` | empty | Optional Hugging Face image classifier |
| `FND_MEDIA_DETECTOR_ENDPOINT` | empty | Optional HTTP media detector returning regions/timestamps |
| `FND_MAX_MEDIA_BYTES` | `50000000` | Largest accepted media upload |
| `FND_ENABLE_AGENT` | `false` | System 2 agent escalation |
| `FND_AGENT_ENDPOINT` / `FND_AGENT_MODEL` / `FND_AGENT_API_KEY` | empty | Legacy single-endpoint agent settings (Ollama default when enabled) |
| `FND_BRAIN_PROVIDER` / `FND_BRAIN_MODEL` | empty (auto) | Brain provider (`ollama`, `openrouter`, `anthropic`, ...) and model. See [`docs/BRAIN.md`](docs/BRAIN.md) |
| `FND_BRAIN_BASE_URL` / `FND_BRAIN_API_KEY` | empty | Optional endpoint and key override for the provider, or a custom endpoint when no provider is set |
| `FND_BRAIN_FALLBACK` | empty | Comma-separated `provider:model` fallback chain |
| `FND_BRAIN_MAX_TURNS` / `FND_BRAIN_MAX_RETRIES` / `FND_BRAIN_TIMEOUT` | `4` / `2` / `60` | Tool loop budget, retries per target and request timeout |
| `FND_BRAIN_SESSION_DB` | empty | SQLite file for brain transcripts |
| `FND_AUX_PROVIDER` / `FND_AUX_MODEL` | empty (main model) | Side-task model for summaries and rewrites |
| `FND_API_KEYS` | empty | Comma-separated API keys; empty means open API |
| `FND_RATE_LIMIT_PER_MINUTE` | `60` | API requests per minute per key or IP; `0` disables |
| `FND_TRUST_PROXY` | `false` | Read client IP from `X-Forwarded-For` behind a trusted proxy |
| `FND_REDIS_URL` | empty | Shared web-check cache and rate limiter |
| `FND_AUDIT_SECRET` | empty | HMAC secret for audit bundle signatures |
| `FND_AUDIT_SQLITE_PATH` / `FND_DATABASE_URL` | empty | Audit storage (SQLite path or PostgreSQL URL) |
| `FND_AUDIT_DIR` | empty | Write each audit bundle as a JSON file |
| `FND_WEBHOOK_URL` / `FND_SLACK_WEBHOOK_URL` | empty | Post a short summary to any JSON webhook (self-hosted or hosted) |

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
  "confidence": 96.8,
  "reason": "The language model found wording and structure that are typical of factual reporting.",
  "method": "RoBERTa deep learning",
  "evidence": [],
  "trail": [
    {"stage": "ai", "status": "info", "detail": "AI-generated (AI likelihood 95.7%, AI text classifier (...))"},
    {"stage": "web", "status": "skipped", "detail": "live check disabled"},
    {"stage": "transformer", "status": "hit", "detail": "Real at 96.8%"}
  ],
  "truncated": false,
  "ai_generated": {
    "label": "AI-generated",
    "ai_probability": 95.7,
    "method": "AI text classifier (Hello-SimpleAI/chatgpt-detector-roberta)",
    "reason": "The AI-text classifier judged the wording as likely AI-generated.",
    "signals": [
      "formulaic phrases: furthermore, moreover, in conclusion, it is important to note",
      "very even sentence lengths (variation 0.33)",
      "no contractions at all"
    ]
  }
}
```

This sample comes from a real offline run (`FND_OFFLINE=true`, `FND_ENABLE_WEB_CHECK=false`) on an AI-style paragraph. The main verdict (`Real`) and the separate AI-text result (`AI-generated`) come from independent models.

Send `{"url": "https://..."}` instead of `text` to analyse a page.

The response also includes `content_type`, `claims`, `decision`, `conflict`, `clickbait`, `provenance` and the signed `audit` bundle. `ai_generated` now also has `ai_span_ratio` and `flagged_spans`. Use `POST /api/analyze-media` for image, video or audio files. Use `GET /api/audit/<id>` to fetch a stored bundle, and `GET /api/audit/<id>/export` (or `?format=md`) to download the audit as JSON or a newsroom Markdown report. Full details: [`docs/PLATFORM.md`](docs/PLATFORM.md).

With `FND_API_KEYS` set, `/api/*` requires `X-API-Key: <key>` or `Authorization: Bearer <key>`. Rate-limited responses return `429` with `X-RateLimit-*` and `Retry-After` headers.

Status codes: `200` verdict returned, `401` bad or missing API key, `422` bad input or unreadable URL, `413` body too large, `429` rate limit, `404` unknown route, `503` media check disabled, `500` internal error.

`GET /health` returns the state of each engine:

```json
{
  "status": "ok",
  "version": "0.2.0",
  "offline_mode": false,
  "engines": {"web": "ready", "transformer": "lazy", "legacy": "missing", "ai": "lazy"}
}
```

`status` is `degraded` with HTTP 503 when no Real/Fake engine can answer. The auxiliary `ai` check is listed but does not count for readiness.

## Train the fallback model

The TF-IDF fallback needs `model.pkl` and `vector.pkl`. Earlier versions of this repository used those files but never published them, so the stage always failed. Create them from a CSV with `text` and `label` columns (`1` = fake, `0` = real):

```bash
pip install -r requirements-ml.txt
python train.py --data data/news.csv --download-nltk
```

The script writes `model.pkl`, `vector.pkl` and `metrics.json`, prints the accuracy and the F1 score, and reloads the files through the app code path as a last check.

Training and inference use the same `legacy_preprocess` function, so the results match. Keep the pickle files out of git; they are in `.gitignore`.

## Docker

Pull the published image (built by [`.github/workflows/docker-publish.yml`](.github/workflows/docker-publish.yml)):

```bash
docker run --rm -p 5000:5000 ghcr.io/rdxhemadri/fake-news-detection-system:latest
```

Or build it locally:

```bash
docker build -t fake-news-detector .
docker run --rm -p 5000:5000 -e FND_DEBUG=false fake-news-detector
```

`gunicorn` is part of `requirements.txt`, so the image starts without extra steps. The container listens on port 5000, runs one Gunicorn worker because the model lives in memory once per process, and has a health check on `/health`. To keep the Hugging Face model cache between containers, add `-v fnd-hf-cache:/home/app/.cache/huggingface`.

## Project layout

```
app.py                  entry point for `python app.py` and Gunicorn
train.py                trains the TF-IDF fallback
fnd/
  config.py             settings from environment variables
  text_utils.py         cleaning, similarity, sentence-aware truncation
  scraper.py            URL safety check and article extraction
  claims.py             claim extraction and check-worthiness scoring
  decision.py           System 1 gatekeeper (heuristic, local NLI or Laya/Kev/Jev HTTP)
  nli.py                optional local NLI evidence stance model
  web_check.py          claim-level trusted sources, fact-checkers, stance and cache
  transformer.py        RoBERTa stage, loaded on first use
  legacy.py             TF-IDF stage
  ai_detect.py          separate AI-generated text check with span coverage
  provenance.py         hashes, metadata, C2PA, domain/TLS and fact-check lookups
  media.py              image, video and audio analysis with optional detectors
  audit.py              signed audit bundles and SQLite/PostgreSQL storage
  security.py           API keys and rate limiting
  cache.py              memory or Redis TTL cache
  agent.py              optional System 2 escalation on the brain runtime
  brain/                model brain: provider profiles, runtime resolver, client,
                        tools, prompt tiers, agent loop, sessions, aux client, CLI
  webhooks.py           optional generic/Slack webhook notification
  detector.py           pipeline, verdict object, engine status
  app.py                Flask app factory and routes
templates/              index, result and error pages
static/                 shared CSS and JavaScript
benchmark/              50-item dataset, runner, raw results and REPORT.md
scripts/                helper script for GitHub metadata and demo recording
docs/                   screenshots, demo GIF, GitHub Pages demo, Colab notebook, PLATFORM.md, BRAIN.md
extension/              Manifest V3 browser extension (load unpacked)
.github/workflows/      CI, release and GHCR Docker publish workflows
.devcontainer/          GitHub Codespaces dev environment
SUPPORT.md              where to ask for help
CITATION.cff            citation metadata for research use
AGENTS.md               short rules for AI coding agents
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
- **Stance detection is still a heuristic by default.** Claim-level search and debunk cues reduce false support, but they are not a trained NLI model. Turn on the free local NLI model (`FND_ENABLE_NLI=true`), connect Laya, Kev, Jev or another provider, and read the evidence links.
- **Search quality is limited** by the search backend, rate limits and the wording of each claim query.
- **Provenance is optional and partial.** C2PA needs `c2pa-python`; domain age needs `python-whois`. Fact-check search is free and keyless by default; a Google Fact Check key is optional BYOK. Domain reputation comes from the free CRED-1 negative-signal list: a domain that is not listed is unknown, not proven reliable. The open ClaimReview feed is about 200 MB, so live search uses `ddgs` unless you build the local index. A missing C2PA manifest is common and is not proof of manipulation.
- **Media ML detection is not bundled.** The app ships deterministic hashes, metadata and C2PA. Configure a local image model or a remote detector for deepfake scores, regions and timestamps. Video and audio models are not included.
- **System 2 agent is optional.** It runs on the model brain: a local open-weight model through Ollama by default when enabled, or a hosted provider with your own key. It is off by default, can be wrong, and should not be treated as a source of truth. See [`docs/BRAIN.md`](docs/BRAIN.md).
- **Audit bundles are only tamper-evident with a secret.** Without `FND_AUDIT_SECRET`, anyone can recompute the hash. Keep the secret on the server.
- **API keys and rate limits are off by default** for local use. Turn them on before a public deployment.
- **Benchmark numbers are from the previous release.** `benchmark/REPORT.md` predates claim-level verification and satire routing. Rerun `python benchmark/run_benchmark.py` to publish fresh numbers.
- **AI-text check is a weak signal.** AI-text classifiers make false-positive and false-negative mistakes. In our own test, the classifier called a neutral, four-sentence news paragraph `AI-generated` with 94.8% likelihood. The offline heuristic is weaker still. A second AI tool can also polish human writing so the style looks generated. Do not use this label as proof of cheating or fraud.
- **Benchmark is small.** The 50-item [benchmark](benchmark/REPORT.md) is for finding failure modes, not for claiming a general accuracy. Real items come from live RSS feeds on one day, and the TF-IDF fallback used only 6,000 training rows.
- **Not a verdict.** Treat the output as a hint and a starting point for reading. Nothing here replaces a human fact-checker.
- **Single process by default.** The result cache and rate limiter live in memory unless `FND_REDIS_URL` is set. Audit bundles live in memory unless `FND_AUDIT_SQLITE_PATH` or `FND_DATABASE_URL` is set.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the full plan, the ownership map and a list of good first issues. The next priorities are:

- [ ] Rerun the benchmark after claim-level verification and add a held-out split
- [ ] Train a satire classifier instead of benchmark-specific regex cues
- [ ] Cross-encoder/NLI re-ranking of search evidence (connect DeBERTa or a System 1 provider)
- [ ] Audio/video deepfake wrappers and a self-hosted reverse-image hash index
- [ ] Language detection and multilingual models (mDeBERTa or XLM-R)
- [ ] Batch API, durable webhook retries and a Slack/Mattermost slash command

## Deep review, free models and training

- [Deep review: gaps, priorities and newsroom scale](docs/REVIEW.md)
- [Free models, free GPUs, datasets and licenses](docs/FREE_MODELS.md)
- [Training and fine-tuning recipes](training/README.md) (no subscription or own GPU needed)

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. For a security problem, follow [SECURITY.md](SECURITY.md) and do not open a public issue. Need help first? Read [SUPPORT.md](SUPPORT.md).

Good first issues are listed in [ROADMAP.md](ROADMAP.md#good-first-issues-small-scoped-no-gpu-needed). Pull requests get automatic area labels, and first-time contributors get a short welcome message. You can start in GitHub Codespaces with the badge at the top. The dev container installs the test dependencies and forwards port 5000. Locally, run `make check` to run lint and tests together, or `make hooks` to install the optional pre-commit hook. Maintainers publish releases with the **Release** workflow (`.github/workflows/release.yml`) by tag `v*` or by manual run.

## Sponsor this project

Fake News Detection System is free and open source under the MIT License, with no paid tier or locked features.

If this tool saves your team time or you want to support open misinformation research, evaluation datasets, and multilingual support, 
you can sponsor development via the **Sponsor** button at the top of this repository. 
Organizations that need a formal invoice or fiscal-host receipt can open an issue to coordinate sponsorship.

## License

MIT, see [LICENSE](LICENSE).

The RoBERTa model and the training dataset have their own licenses. Check them before commercial use.
