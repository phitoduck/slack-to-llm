#!/usr/bin/env bash
set -euo pipefail

REPO="phitoduck/slack-to-llm"

echo "=== Creating public repo: $REPO ==="
gh repo create "$REPO" --public --description "Export Slack messages into TOON format for LLM context" --source . --push

echo ""
echo "=== Done ==="
echo "https://github.com/$REPO"
