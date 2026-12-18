#!/usr/bin/env bash
# Keeps CLAUDE.md (Claude Code) and AGENTS.md (Codex) byte-identical.
#
#   scripts/sync_agent_docs.sh --from CLAUDE.md   copy CLAUDE.md -> AGENTS.md
#   scripts/sync_agent_docs.sh --from AGENTS.md   copy AGENTS.md -> CLAUDE.md
#   scripts/sync_agent_docs.sh --check            exit 1 if they differ (CI + Stop hook)
#   scripts/sync_agent_docs.sh --hook             Claude Code PostToolUse hook: reads the tool
#                                                 JSON on stdin; if the edited file is one of the
#                                                 two, copies it over the other.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
CLAUDE="$ROOT/CLAUDE.md"
AGENTS="$ROOT/AGENTS.md"

sync_from() {
  case "$(basename "$1")" in
    CLAUDE.md) cp "$CLAUDE" "$AGENTS"; echo "synced CLAUDE.md -> AGENTS.md" ;;
    AGENTS.md) cp "$AGENTS" "$CLAUDE"; echo "synced AGENTS.md -> CLAUDE.md" ;;
    *) echo "usage: --from CLAUDE.md|AGENTS.md" >&2; exit 2 ;;
  esac
}

case "${1:-}" in
  --check)
    if cmp -s "$CLAUDE" "$AGENTS"; then
      echo "ok: CLAUDE.md and AGENTS.md are identical"
    else
      echo "CLAUDE.md and AGENTS.md differ. Run: scripts/sync_agent_docs.sh --from <the file you edited>" >&2
      diff "$CLAUDE" "$AGENTS" >&2 || true
      exit 1
    fi ;;
  --hook)
    f="$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')"
    [ -n "$f" ] && [ -f "$f" ] || exit 0
    abs="$(cd "$(dirname "$f")" && pwd -P)/$(basename "$f")"
    [ "$abs" = "$CLAUDE" ] || [ "$abs" = "$AGENTS" ] || exit 0
    sync_from "$abs" ;;
  --from)
    sync_from "${2:?--from needs CLAUDE.md or AGENTS.md}" ;;
  *)
    echo "usage: sync_agent_docs.sh --check | --hook | --from CLAUDE.md|AGENTS.md" >&2; exit 2 ;;
esac
