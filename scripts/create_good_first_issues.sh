#!/usr/bin/env bash
# Create the starter "good first issue" list with the GitHub CLI.
#
# Requires: gh (https://cli.github.com) and `gh auth login`.
# Usage:
#   ./scripts/create_good_first_issues.sh
#   REPO=owner/name ./scripts/create_good_first_issues.sh
set -euo pipefail

REPO="${REPO:-rdxhemadri/Fake-News-Detection-System}"

if ! command -v gh >/dev/null 2>&1; then
    echo "GitHub CLI (gh) is required: https://cli.github.com" >&2
    exit 1
fi

gh label create "good first issue" --repo "$REPO" --color "7057ff" \
    --description "Good for newcomers" --force >/dev/null
gh label create "help wanted" --repo "$REPO" --color "008672" \
    --description "Extra attention is needed" --force >/dev/null

create_issue() {
    local title="$1"
    local body="$2"
    gh issue create --repo "$REPO" --title "$title" --body "$body" \
        --label "good first issue" --label "help wanted"
}

create_issue \
    "Add 10 new benchmark items with source URLs and expected labels" \
    "Add labelled rows to benchmark/dataset.jsonl with a source URL, a licence note and the expected label. Do not change benchmark/heldout.jsonl. See CONTRIBUTING.md and benchmark/README.md."

create_issue \
    "Add edge-case tests for fnd/clickbait.py" \
    "Cover emoji, all-caps headlines, very short text and plain news prose. Tests must not use the network or a model. See tests/test_new_features.py for the existing style."

create_issue \
    "Add more fact-checker domains for India, Africa and Latin America" \
    "Extend DEFAULT_FACT_CHECKERS in fnd/config.py with outlets that publish corrections. Add a short test or note in CONTRIBUTING.md."

create_issue \
    "Add a --format markdown option to benchmark/run_benchmark.py" \
    "Write the per-item results table as Markdown so contributors can paste results into an issue. Keep the current JSON/console output as the default."

create_issue \
    "Add FTS5 full-text search over saved brain sessions" \
    "Extend fnd/brain/sessions.py with a search method and a CLI subcommand. Use SQLite FTS5 (no extra dependency) and add tests in tests/test_brain.py."

create_issue \
    "Add a sample check_fn availability example for brain tools" \
    "Show how a tool becomes unavailable when a dependency (for example an API key or local file) is missing. Update fnd/brain/tools.py docs and tests/test_brain.py."

create_issue \
    "Add a --jsonl batch mode to the fnd CLI" \
    "Accept one article per line or a JSONL file in fnd/__main__.py and print one JSON result per row. Add tests with fake detectors in tests/test_cli.py."

create_issue \
    "Add a model card template under training/models/" \
    "Create training/models/TEMPLATE.md with base model, data, licence, seed, hyperparameters, validation and held-out scores, known failures and author. Link it from docs/MODELS.md."
