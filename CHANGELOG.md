# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

### Fixed

- The Gemini OpenAI-compatible base URL (`/v1beta/openai`) is kept as is. It no longer gets an extra `/v1` path.
- Auto-detection now uses `FND_BRAIN_BASE_URL` (or `brain_base_url`) as a custom endpoint when no provider is set. This also works when no model is set.
- The brain modules use `datetime.timezone.utc` instead of `datetime.UTC`, so the test suite passes on Python 3.10 again.
- The package version is `0.2.0` in `pyproject.toml`, `fnd/__init__.py`, `CITATION.cff` and the README example, to match the `v0.2.0` tag and the changelog.

## [0.2.0] - 2026-12-19

### Added

- Hermes-style model brain (`fnd/brain/`): provider registry for local open-weight servers (Ollama, vLLM, llama.cpp, LM Studio) and hosted providers (OpenRouter, OpenAI, Anthropic, Gemini, DeepSeek, Groq, Together, Fireworks, Hugging Face, Mistral, xAI, Nous, custom), runtime resolution with local-first auto-detection, key scoping, credential pools, retry and fallback chains.
- Brain client with two API modes (`chat_completions` and native Anthropic `messages`), reasoning capture, tool calls, turn-budgeted agent loop, tiered system prompt, free fact-check tools (`web_search`, `reference_lookup`, `fetch_url`, `check_domain`, `extract_claim_terms`, `evidence_stance`), optional SQLite sessions, auxiliary model routing and `python -m fnd.brain` CLI.
- `GET /api/brain` status route, `FND_BRAIN_*` and `FND_AUX_*` settings, and `docs/BRAIN.md` setup guide for local models and optional API keys.
- System 2 escalation (`fnd/agent.py`) now runs on the brain runtime with tools, fallback and retries; legacy `FND_AGENT_ENDPOINT` settings still work.

- Claim extraction and check-worthiness scoring (`fnd/claims.py`). The web check now searches individual claims instead of only the first two sentences.
- System 1 gatekeeper (`fnd/decision.py`): content type (`news_report`, `satire_parody`, `opinion`, `rumor_forward`, `press_release`), check-worthiness and evidence stance (`supports`, `refutes_debunks`, `mentions_only`, `unrelated`). Default local heuristic; optional Laya, Kev, Jev or compatible HTTP provider.
- Satire routing: satire pieces return `Satire` instead of being forced into `Real` or `Fake`.
- Debunk-aware web verification: corrections and debunks from fact-checkers or trusted outlets now count as contradiction, not support.
- Partial AI-text scoring with `ai_span_ratio` and `flagged_spans` in `fnd/ai_detect.py`.
- Provenance and OSINT layer (`fnd/provenance.py`): SHA-256, EXIF/XMP, perceptual hash, C2PA Content Credentials, domain/TLS, keyless fact-check search via `ddgs`, and optional OpenAlex/Crossref/Wikidata/Wikipedia/GDELT/Wayback lookups. Google Fact Check Tools API is now optional BYOK only.
- Free and open-source first defaults: keyless fact-check lookup, generic webhook (self-hosted Mattermost/Rocket.Chat compatible), and Ollama as the default System 2 agent endpoint. Paid or hosted models are optional bring-your-own-key.
- Optional local NLI evidence stance (`fnd/nli.py`, `FND_ENABLE_NLI`): uses a small open model such as `cross-encoder/nli-deberta-v3-xsmall` on CPU, with automatic fallback to the heuristic.
- Keyless RDAP domain registration lookup in `fnd/provenance.py` (works without extra packages; `python-whois` remains optional).
- Multimodal media analysis (`fnd/media.py`) and routes `/analyze-media` and `/api/analyze-media` for image, video and audio files, with optional local image classifier or remote detector regions/timestamps.
- Signed audit bundles (`fnd/audit.py`) with record hash, optional HMAC-SHA256 signature, SQLite/PostgreSQL storage, JSON export and `GET /api/audit/<id>`.
- API keys (`FND_API_KEYS`), rate limiting (`FND_RATE_LIMIT_PER_MINUTE`) and shared Redis cache/limiter (`FND_REDIS_URL`).
- Optional System 2 agent escalation (`fnd/agent.py`) for uncertain results or conflicting evidence.
- Optional webhook summary (`fnd/webhooks.py`), with `FND_WEBHOOK_URL` for any JSON webhook and `FND_SLACK_WEBHOOK_URL` as an alias.
- Manifest V3 browser extension scaffold in `extension/`.
- `requirements-platform.txt`, `make install-platform`, `docs/PLATFORM.md` and expanded configuration/API docs.
- Release workflow (`.github/workflows/release.yml`) that creates a GitHub Release on `v*` tags or on manual run, including a `v0.1` default tag.
- GitHub Codespaces dev container (`.devcontainer/devcontainer.json`) with test dependencies and port 5000 forwarded.
- Dependabot configuration for pip, GitHub Actions and Docker updates.
- Issue template chooser (`.github/ISSUE_TEMPLATE/config.yml`), question issue form, `SUPPORT.md`, `CITATION.cff`, `.editorconfig`, optional pre-commit configuration and `AGENTS.md`.
- Makefile targets `check` (lint and tests) and `hooks` (install pre-commit).

### Fixed

- CI now installs `requirements.txt` before pytest, so tests that use `requests` pass on every matrix version.
- The Docker publish workflow now sets up Docker Buildx before the build step, so the GitHub Actions cache works on the first run. It also tags the image with the branch or release tag name.

## [2.1.0] - 2026-12-18

### Added

- Separate AI-generated text check (`fnd/ai_detect.py`). It returns `AI-generated`, `Human-written` or `Uncertain` with an `ai_probability` score, and it never changes the Real/Fake verdict. It uses `Hello-SimpleAI/chatgpt-detector-roberta` when PyTorch is installed and falls back to a dependency-free stylometric heuristic.
- Result-page panel and API field (`ai_generated`) for the AI-text check, plus `FND_ENABLE_AI_CHECK`, `FND_ENABLE_AI_TRANSFORMER` and `FND_AI_MODEL` settings.
- 50-item benchmark (`benchmark/`): 20 real news items, 20 viral hoaxes (including Indian English / WhatsApp-forward style) and 10 satire pieces, with per-stage results and a report of RoBERTa's 100% confident mistakes.
- GitHub Pages zero-backend demo (`docs/index.html` and `docs/demo.js`) with the offline AI-text heuristic in JavaScript.
- Google Colab notebook (`docs/demo.ipynb`) for running the full pipeline on free cloud CPU.
- GitHub Actions workflow (`.github/workflows/docker-publish.yml`) that builds `Dockerfile` and publishes `ghcr.io/rdxhemadri/fake-news-detection-system:latest` on pushes to `main` and `v*` tags.
- `make run` target, plus a GitHub About helper that sets the homepage, topics and GitHub Pages.
- README: demo badges, short demo GIF, AI-text section, benchmark summary and demo instructions.

### Removed

- Hugging Face Spaces deploy files (`deploy/huggingface-space/`, `scripts/deploy_space.py`, `docs/DEPLOY_DEMO.md`). Free Docker Spaces are no longer available.

### Fixed

- The Docker image now listens on port 5000 to match `python app.py` and the documented `docker run` command.
- `train.py` no longer passes the removed `n_jobs` argument to scikit-learn `LogisticRegression` (it crashed on scikit-learn 1.10).

## [2.0.0] - 2026-12-14

### Fixed

- The transformer model id was wrong (`hamzab/roberta-fake-news-detector` does not exist). The app now uses `hamzab/roberta-fake-news-classification`, and model labels are mapped from `FAKE`/`TRUE` explicitly.
- `requirements.txt` was saved as UTF-16, so `pip install -r requirements.txt` failed on every platform. The file is now UTF-8 text and is split into core, ML and dev sets.
- The result page used CSS variables that were never defined, so the page had no background or text colour. Styles are now in one shared stylesheet.
- The error block always said "Input is Empty", even for a scraper failure or a model error. Each case now has its own message.
- The "Precision" label next to the confidence bar was wrong. The value is the model score, and the label now says confidence.
- The fallback model files were missing. `train.py` now creates `model.pkl` and `vector.pkl`, and the stage is skipped with a clear log line when they are absent.
- The UI icons used Font Awesome Pro names, which free accounts do not load.

### Added

- `gunicorn` in `requirements.txt`, so the Docker image can start the command it declares.
- Screenshots of the start and result pages, and a verified-run section in the README.
- SSRF protection: only `http` and `https`, no embedded credentials, and no private, loopback or link-local addresses.
- Multi-stage pipeline with a visible trail of which stage answered and why.
- Evidence list on the result page with links to the pages that were used.
- JSON API (`POST /api/predict`) and `/health` endpoint that reports the state of each engine.
- `FND_*` environment settings for models, limits, offline mode and source lists.
- Result cache with a time to live, so a repeated check does not call the search API again.
- Sentence-aware truncation before the model, instead of a hard cut at a character count.
- Graceful degradation: no internet, no torch or no model still gives a usable answer.
- Test suite with 40+ tests that needs no network and no PyTorch.
- CI workflow, Dockerfile, Makefile, issue and pull request templates, `SECURITY.md`, `CONTRIBUTING.md` and MIT `LICENSE`.

### Changed

- The app is a package (`fnd/`) with a Flask app factory, so tests and other apps can build it.
- Logging uses `logging` instead of `print`.
- The web stage no longer reports fixed 98% confidence; the score depends on how many sources agree.
- Debug mode is off by default and set by `FND_DEBUG`, not hard-coded.

## [1.0.0] - 2025

- First public version: Flask app, RoBERTa pipeline, DuckDuckGo search, two HTML pages.
