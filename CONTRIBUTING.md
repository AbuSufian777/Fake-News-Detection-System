# Contributing

Thanks for helping. This guide keeps changes easy to review.

## Set up a dev environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
make run    # or: python app.py
make test
make lint
```

You do not need PyTorch to work on the web layer, the pipeline or the tests: they use test doubles. Install `requirements-ml.txt` only when you change the model code.

## Before you open a pull request

1. Run `pytest`. All tests must pass.
2. Run `ruff check .`. Fix the warnings you introduced.
3. Describe what you changed and how you checked it.
4. Keep one pull request focused on one problem.

## Code rules

- Python 3.10 or newer. Add type hints on public functions.
- No heavy import at module level. `torch`, `transformers`, `nltk`, `ddgs` and `newspaper` load inside the function that uses them, so the app starts without them.
- A pipeline stage must never raise. Log it, record it in the trail, and let the next stage run.
- Do not invent a confidence number. Report the number the model gives you.
- New behaviour needs a test. Tests must not touch the network.

## Adding a trusted source or a fact-checker

Edit `DEFAULT_TRUSTED_SOURCES` or `DEFAULT_FACT_CHECKERS` in `fnd/config.py`, or set `FND_TRUSTED_SOURCES` / `FND_FACT_CHECKERS` at runtime. Only add outlets with a public corrections policy.

## Reporting a bug

Use the bug report form. Include the input, the expected result, the actual result and the log lines around the error. Remove private text from logs first.

## Commit messages

Short subject in the imperative, then the reason:

```
Add SSRF guard to the scraper

A public deployment could fetch localhost URLs and cloud metadata endpoints.
The guard resolves the host and rejects private, loopback and link-local IPs.
```
