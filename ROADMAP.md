# Roadmap and good first issues

This file is the public plan for the project. The aim is simple: **free, local
and open-source verification that a newsroom can run on one server**, with
paid hosted services kept optional. For the comparison with flagship open
source projects, out-of-the-box steps and contributor growth plan, read
[`docs/FLAGSHIP.md`](docs/FLAGSHIP.md) and [`GOVERNANCE.md`](GOVERNANCE.md).

## Done

- [x] Separate AI-generated text check (classifier + offline heuristic)
- [x] 50-item public benchmark with a report of misses and confident errors
- [x] Claim extraction and claim-level search queries
- [x] Debunk-aware evidence stance and satire routing via System 1 gatekeeper
- [x] Partial AI-text span coverage (`ai_span_ratio`, `flagged_spans`)
- [x] Provenance hashes, metadata, C2PA hook, domain/TLS and keyless fact-check search
- [x] Media upload with deterministic provenance and optional detector output
- [x] Signed audit bundles, SQLite/PostgreSQL storage, `/api/audit/<id>` and JSON/Markdown export
- [x] API keys, rate limiting and shared Redis cache
- [x] Manifest V3 browser extension scaffold and generic webhook (Slack compatible)
- [x] Hermes-style model brain: providers, key pool, fallback chain, tool loop, sessions, prompt tiers
- [x] Free local NLI stance option, keyless RDAP domain lookup and claim-level web check
- [x] Free domain reputation lookup with CRED-1 (negative-signal list, keyless)
- [x] Separate clickbait / sensationalism signal (heuristic + optional local classifier)
- [x] Local SQLite index builder for the open ClaimReview feed
- [x] Brain tool availability gating and no-LLM pruning of old tool results
- [x] Trained satire/parody classifier with a frozen 24-item held-out evaluation
- [x] Retrained satire model with 285 curated examples: held-out recall 0.917 with 0 false positives; R09 no longer flagged as satire
- [x] Fresh 50-item benchmark rerun with the current pipeline
- [x] Clickbait, AI-span and satire signals in the clean no-CDN HTML result page
- [x] Production hardening: security headers, request IDs, probes, OpenAPI, Compose, deployment guide
- [x] Ideal model list, pairing rules and phased training/fine-tuning roadmap in `docs/MODELS.md`
- [x] Terminal CLI (`python -m fnd check|media|version`) and one-command `scripts/quickstart.sh`
- [x] Automatic `.env` loading; local image model for images and video keyframes (FFmpeg)
- [x] GitHub About/topics helper, `CODEOWNERS`, `GOVERNANCE.md` and flagship readiness review (`docs/FLAGSHIP.md`)
- [x] GitHub About topics and 8 good-first issues applied through the API; the helper scripts need no `gh`
- [x] Installable package: `pip install .` adds the `fnd` command and includes templates, static files, models and `fnd.brain` in the wheel
- [x] Lossless PNG video keyframes (no JPEG false positives) and tested local image model guidance

## Next: model quality and training (see `docs/MODELS.md`)

- [ ] **Expand the held-out satire set and retrain a multilingual satire encoder.** Current default is TF-IDF logistic regression (held-out recall 0.917, precision 1.000, 0 false positives on 24 items). Target: >0.90 recall on a larger independent set with no new false positives on real news. Base: `mDeBERTa-v3-base` / `xlm-roberta-base`.
- [ ] **Turn on the local NLI stance model in a benchmark run.** Compare `nli-deberta-v3-xsmall`, `DeBERTa-v3-base-mnli-fever-anli` and `mDeBERTa-v3-base-mnli-xnli` on the same set.
- [ ] **Fine-tune a ModernBERT verdict model.** Data: FEVER + LIAR + ISOT + Indian news, deduplicated; report fresh held-out precision, recall and calibration, not one accuracy number.
- [ ] **Run a System 1 decision model run.** Serve a local 4B/9B typed-decision model, measure latency, invalid outputs and false satire flags on the benchmark.
- [ ] **System 2 verifier and judge pairing.** Qwen3.8-27B (or local qwen3:8b) answers with tools; a different-family model judges citations and JSON.
- [ ] **Confidence calibration (reliability diagram / ECE) on the benchmark.** Fit on validation only; report ECE/Brier on held-out data.
- [ ] **Add model cards under `training/models/`** for every fine-tuned checkpoint (data, licence, seed, held-out scores).
- [x] **Local image and video-keyframe detector.** Lossless PNG keyframes via FFmpeg with a Hugging Face `image-classification` model (`Organika/sdxl-detector` tested). Audio (`pellav2` / AASIST4) and full video models (`DefakerOne2`) remain behind the detector contract.

## Next: detection quality

- [x] **Replace satire regex idioms with a trained model.** Specific benchmark phrases were removed; `fnd/satire.py` uses a trained classifier with generic cues only as a fallback.
- [ ] **Expand the benchmark and split it.** Add at least 100 new items across English and Indian languages, with a dev set and a frozen held-out test set. Never tune on the held-out set. The first held-out satire set (24 items) is in `benchmark/heldout.jsonl`.
- [ ] **Cross-encoder re-ranking of evidence by default.** Rerank search snippets with a local DeBERTa/NLI model or a System 1 server before stance scoring.
- [ ] **Check more claims per article.** `WebChecker` currently checks at most 2 claims. Benchmark 3-5 claims with a rate-limit budget.
- [ ] **Language detection and multilingual routing.** Detect Hindi, Marathi, Tamil, Bengali and other scripts; use a multilingual NLI model and translate queries for search.
- [ ] **Audio deepfake detector wrapper.** Add a script that runs AASIST / AASIST-L on 16 kHz audio and returns the detector contract fields (`segments`, `timestamps`).
- [x] **Video keyframe sampler.** Sample lossless PNG frames with FFmpeg, score each with the local image model, and report suspicious timestamp intervals.
- [ ] **Reverse-image lookup adapter.** Define a self-hostable contract for perceptual-hash (pHash/PDQ) matching against an open index.
- [ ] **Calibrated confidence.** Show calibration curves on the benchmark and avoid confidence numbers that look more certain than the model is.
- [x] **Clickbait and AI-text signals in the HTML result page.** Both are rendered in separate panels and never change the verdict.

## Next: model brain (Hermes-style) and platform

- [ ] **Skills / verification playbooks.** Add `skills/*.md` loaded on demand, with a short index in the prompt, like Hermes Agent.
- [ ] **MCP client.** Let users plug MCP evidence servers (Wikidata, archive, fact-check tools) without editing the loop.
- [ ] **Per-claim subagent fan-out.** One isolated subagent per claim, each returning an evidence summary that the parent merges.
- [ ] **Session full-text search.** Add FTS5 search over stored brain sessions.
- [ ] **Trajectory export.** Export tool-call traces as ShareGPT-style JSONL for evaluation and fine-tuning.
- [ ] **Prompt-surface snapshot test.** Save the rendered system prompt and tool schemas so accidental rubric changes fail CI.
- [ ] **Batch API endpoint.** Accept a JSONL/CSV list of articles and return one audit bundle per row with backpressure.
- [ ] **Slack / Mattermost slash command.** Ship a small bot that calls `/api/predict` and posts the signed audit link.
- [ ] **Chrome Web Store / Edge Add-ons listing.** Package and publish the extension, and add a Firefox build.
- [ ] **Usage dashboard.** Per-key counters and export for a self-hosted deployment.

## Next: open research and contribution

- [ ] **Grow reviewers and maintainers.** Follow [GOVERNANCE.md](GOVERNANCE.md) and invite regular contributors to review one area.
- [ ] **Evaluation set as data.** Accept PRs that add labelled items to `benchmark/dataset.jsonl` with source URLs and a license note.
- [ ] **Model card folder.** Add cards for every fine-tuned model under `training/models/` with data, license and held-out scores.
- [ ] **Colab/Kaggle training notebooks.** Keep `training/colab_quickstart.ipynb` current and add a small System 1 server notebook.
- [ ] **More free fact-check feeds and curated domain lists.** Add connectors for more open ClaimReview sources and Iffy.news.
- [ ] **Multilingual interface.** Extract UI strings and add Hindi/Marathi translations.
- [ ] **Newsroom case studies.** Collect short public write-ups from fact-checkers and classrooms that use the project.

## Good first issues (small, scoped, no GPU needed)

Pick one and open an issue or a PR. These need no paid API and no model
download; tests use fakes.

| Idea | Where to start | Size |
| --- | --- | --- |
| Add 10 new benchmark items with source URLs and expected labels | `benchmark/dataset.jsonl` | Small |
| Add tests for `fnd/clickbait.py` edge cases (emoji, all caps, short text) | `tests/` | Small |
| Add more fact-checker domains for India, Africa, Latin America | `fnd/config.py` | Small |
| Add a `--format markdown` option to `benchmark/run_benchmark.py` | `benchmark/run_benchmark.py` | Small |
| Add a model card template under `training/models/` | `training/`, `docs/MODELS.md` | Small |
| Add a note about free API tiers and data privacy to `SUPPORT.md` | `SUPPORT.md` | Small |
| Add simplified Chinese and Spanish README translation links | `README.md`, `docs/` | Medium |
| Add a local `check_fn` availability example for the brain tools | `fnd/brain/tools.py`, `tests/test_brain.py` | Medium |
| Add FTS5 session search | `fnd/brain/sessions.py` | Medium |
| Add a `--jsonl` batch mode to the `fnd` CLI | `fnd/__main__.py`, `tests/test_cli.py` | Medium |

Maintainers can open the first eight ideas as labelled GitHub issues with
`bash scripts/create_good_first_issues.sh`.

## Ownership map

| Area | Folder | First file to read |
| --- | --- | --- |
| Pipeline and decision | `fnd/detector.py`, `fnd/web_check.py`, `fnd/decision.py` | `docs/PLATFORM.md` |
| Model brain | `fnd/brain/`, `fnd/agent.py` | `docs/BRAIN.md` |
| Provenance, domain and media | `fnd/provenance.py`, `fnd/media.py`, `fnd/reputation.py` | `docs/PLATFORM.md` |
| API and UI | `fnd/app.py`, `templates/`, `static/` | `README.md` |
| Training and datasets | `training/` | `training/README.md` |
| Tests and benchmark | `tests/`, `benchmark/` | `CONTRIBUTING.md` |
| Free models and compute | docs only | `docs/FREE_MODELS.md` |
