#!/usr/bin/env bash
# Claude Code SessionStart hook: injects compact Second Brain (LLM Wiki) status into context.
set -euo pipefail

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
LINTER="$PROJECT_DIR/scripts/wiki-lint.py"

if [[ ! -f "$LINTER" ]]; then
  exit 0
fi

SUMMARY="$(python3 "$LINTER" --summary 2>/dev/null || true)"
if [[ -z "$SUMMARY" ]]; then
  exit 0
fi

jq -n --arg ctx "$SUMMARY" '{
  hookSpecificOutput: {
    hookEventName: "SessionStart",
    additionalContext: $ctx
  }
}'
