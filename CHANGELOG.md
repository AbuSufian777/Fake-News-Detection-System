# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- Release workflow (`.github/workflows/release.yml`) that creates a GitHub Release on `v*` tags or on manual run, including a `v0.1` default tag.
- GitHub Codespaces dev container (`.devcontainer/devcontainer.json`) with test dependencies and port 5000 forwarded.
- Dependabot configuration for pip, GitHub Actions and Docker updates.
- Issue template chooser (`.github/ISSUE_TEMPLATE/config.yml`), question issue form, `SUPPORT.md`, `CITATION.cff`, `.editorconfig`, optional pre-commit configuration and `AGENTS.md`.
- Makefile targets `check` (lint and tests) and `hooks` (install pre-commit).

### Fixed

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
