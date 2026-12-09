#!/usr/bin/env bash
# Claude Code Stop hook:
# Verifies wiki integrity and bookkeeping (wiki/index.md + wiki/log.md) when wiki/ pages were edited.
set -euo pipefail

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
LINTER="$PROJECT_DIR/scripts/wiki-lint.py"

INPUT="$(cat)"
STOP_ACTIVE="$(printf '%s' "$INPUT" | jq -r '.stop_hook_active // false' 2>/dev/null || echo "false")"

# Never loop if a previous Stop hook already triggered a follow-up turn.
if [[ "$STOP_ACTIVE" == "true" ]]; then
  exit 0
fi

cd "$PROJECT_DIR"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  exit 0
fi

CHANGED="$(git status --porcelain -- wiki/ 2>/dev/null || true)"
if [[ -z "$CHANGED" ]]; then
  exit 0
fi

REASONS=()

# Run full deterministic lint when wiki/ has pending edits.
if [[ -f "$LINTER" ]]; then
  LINT_OUT="$(python3 "$LINTER" 2>&1)" || {
    REASONS+=("Wiki linter failed:"$'\n'"$LINT_OUT")
  }
fi

# Check whether any non-meta wiki page changed without touching wiki/log.md.
CONTENT_CHANGED="$(printf '%s\n' "$CHANGED" | grep -vE ' wiki/(index|log)\.md$' || true)"
LOG_CHANGED="$(printf '%s\n' "$CHANGED" | grep -E ' wiki/log\.md$' || true)"

if [[ -n "$CONTENT_CHANGED" && -z "$LOG_CHANGED" ]]; then
  REASONS+=("Wiki pages were modified without appending an entry to wiki/log.md (see WIKI_SCHEMA.md).")
fi

if (( ${#REASONS[@]} > 0 )); then
  REASON_TEXT="$(printf '%s\n' "${REASONS[@]}")"
  jq -n --arg reason "$REASON_TEXT" '{
    decision: "block",
    reason: $reason
  }'
fi
