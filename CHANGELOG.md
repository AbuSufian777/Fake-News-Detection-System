# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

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
