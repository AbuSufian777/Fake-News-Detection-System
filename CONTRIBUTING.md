# Contributing

Thanks for helping. This guide keeps changes easy to review.

## Set up a dev environment

Zero setup: click **Open in GitHub Codespaces** in the README. The dev container installs the test dependencies and forwards port 5000.

Or set up locally:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
make run    # or: python app.py
make check  # lint and tests together
```

`make hooks` installs an optional pre-commit hook that runs `ruff` before each commit.

You do not need PyTorch to work on the web layer, the pipeline or the tests: they use test doubles. Install `requirements-ml.txt` only when you change the model code.

## Before you open a pull request

1. Run `pytest`. All tests must pass.
2. Run `ruff check .`. Fix the warnings you introduced.
3. Describe what you changed and how you checked it.
4. Keep one pull request focused on one problem.

## Where to start

- Pick an idea from [ROADMAP.md](ROADMAP.md#good-first-issues-small-scoped-no-gpu-needed). Most of them need no GPU and no API key.
- Data and benchmark PRs are welcome: add labelled items to `benchmark/dataset.jsonl` with a source URL, a license note and the expected label.
- Docs fixes, translations and new free fact-check sources are valuable too.
- Pull requests get area labels automatically (`.github/labeler.yml`).

## Ownership map

| Area | Folder | First file to read |
| --- | --- | --- |
| Pipeline and decision | `fnd/detector.py`, `fnd/web_check.py`, `fnd/decision.py` | `docs/PLATFORM.md` |
| Model brain | `fnd/brain/`, `fnd/agent.py` | `docs/BRAIN.md` |
| Provenance, domain and media | `fnd/provenance.py`, `fnd/media.py`, `fnd/reputation.py` | `docs/PLATFORM.md` |
| API and UI | `fnd/app.py`, `templates/`, `static/` | `README.md` |
| Training and datasets | `training/` | `training/README.md` |
| Tests and benchmark | `tests/`, `benchmark/` | this guide |
| Free models and compute | docs only | `docs/FREE_MODELS.md` |

## Code rules

- Python 3.10 or newer. Add type hints on public functions.
- No heavy import at module level. `torch`, `transformers`, `nltk`, `ddgs` and `newspaper` load inside the function that uses them, so the app starts without them.
- A pipeline stage must never raise. Log it, record it in the trail, and let the next stage run.
- Do not invent a confidence number. Report the number the model gives you.
- New behaviour needs a test. Tests must not touch the network, load a model or need an API key. Use injected fakes, like `tests/test_brain.py` and `tests/test_new_features.py`.
- Never tune on the held-out benchmark set. Keep evaluation data separate from training data.
- Keep the free, keyless default: a paid or hosted service is always optional and BYOK.

## Review principles

- Prefer interfaces over special cases: a new detector, provider or source should use an existing contract.
- One logical change per pull request.
- Do not change a verdict stage or a prompt rule without a test that shows the new behaviour.
- Report what you checked, and what you could not check (for example a live model call).

## Adding a trusted source or a fact-checker

Edit `DEFAULT_TRUSTED_SOURCES` or `DEFAULT_FACT_CHECKERS` in `fnd/config.py`, or set `FND_TRUSTED_SOURCES` / `FND_FACT_CHECKERS` at runtime. Only add outlets with a public corrections policy.

## Reporting a bug or asking a question

Use the bug report or question form. Include the input, the expected result, the actual result and the log lines around the error. Remove private text from logs first. [SUPPORT.md](SUPPORT.md) lists the other help paths.

## Releases

Maintainers publish a release by pushing a `v*` tag or by running the **Release** workflow with a tag such as `v0.2.0`. `.github/workflows/release.yml` creates the GitHub Release with generated notes. `.github/workflows/docker-publish.yml` publishes the Docker image for the same tag.

## Commit messages

Short subject in the imperative, then the reason:

```
Add SSRF guard to the scraper

A public deployment could fetch localhost URLs and cloud metadata endpoints.
The guard resolves the host and rejects private, loopback and link-local IPs.
```
