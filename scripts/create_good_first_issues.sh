#!/usr/bin/env bash
# Create the starter "good first issue" list through the GitHub API.
#
# Needs no extra tool: it uses Python 3 and GITHUB_TOKEN (with repo scope) or
# asks for the token in hidden input. Safe to run again: existing titles are
# skipped. Use --dry-run to list the issues without creating them.
#
# Usage:
#   ./scripts/create_good_first_issues.sh
#   ./scripts/create_good_first_issues.sh --dry-run
#   GITHUB_REPO=owner/name ./scripts/create_good_first_issues.sh
set -euo pipefail

exec python3 "$(dirname "$0")/create_good_first_issues.py" "$@"
