#!/usr/bin/env bash
# Claude Code PostToolUse hook (Write|Edit|MultiEdit):
# - Guards raw/ immutability
# - Incrementally lints edited wiki/ pages (frontmatter, wikilinks, index coverage)
set -euo pipefail

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
LINTER="$PROJECT_DIR/scripts/wiki-lint.py"

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // .tool_input.path // empty' 2>/dev/null || true)"

if [[ -z "$FILE_PATH" ]]; then
  exit 0
fi

# Normalize to path relative to project dir.
REL_PATH="${FILE_PATH#"$PROJECT_DIR"/}"

if [[ "$REL_PATH" == raw/* && "$REL_PATH" != "raw/README.md" ]]; then
  MSG="Second Brain guard: '$REL_PATH' is under raw/ (immutable source layer per WIKI_SCHEMA.md). Never modify existing raw sources; if this is a newly dropped source, ingest it into wiki/sources/, update affected wiki/entities/ and wiki/concepts/, refresh wiki/index.md, and append to wiki/log.md."
  jq -n --arg ctx "$MSG" '{
    hookSpecificOutput: {
      hookEventName: "PostToolUse",
      additionalContext: $ctx
    }
  }'
  exit 0
fi

if [[ "$REL_PATH" == wiki/*.md && -f "$LINTER" ]]; then
  OUT="$(python3 "$LINTER" --check-file "$FILE_PATH" 2>&1 || true)"
  if [[ -n "$OUT" ]]; then
    jq -n --arg ctx "Wiki lint feedback for ${REL_PATH}:"$'\n'"${OUT}" '{
      hookSpecificOutput: {
        hookEventName: "PostToolUse",
        additionalContext: $ctx
      }
    }'
  fi
fi
