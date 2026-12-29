#!/bin/bash
# Update this ghost-editor checkout to the latest version on GitHub, then refresh the skill links.
#   bash ~/.claude/skills/ghost-editor/scripts/update.sh
# Fast-forward only: local edits stay as they are; a checkout with its own commits is left alone and told how to proceed.
S="$(cd "$(dirname "$0")/.." && pwd)"
case "$S" in */.claude/plugins/*) [ "$(basename "$0")" = update.sh ] && echo "Installed as a Claude Code plugin: update with /plugin instead."; exit 0;; esac
cd "$S" || exit 1
before="$(git describe --tags --always 2>/dev/null)"
if ! git fetch --quiet --tags origin; then
  echo "update: could not reach GitHub; nothing changed"; exit 1
fi
branch="$(git rev-parse --abbrev-ref HEAD)"
if ! git merge --ff-only --quiet "origin/$branch" 2>/dev/null; then
  echo "update: this checkout has its own commits or edits that clash with the update; nothing changed."
  echo "        See them with: git -C \"$S\" status"
  exit 1
fi
bash "$S/scripts/link_skills.sh"
rm -f "$S/.git/ghost-editor-update-check"
after="$(git describe --tags --always 2>/dev/null)"
if [ "$before" = "$after" ]; then echo "ghost-editor is up to date ($after)"
else echo "ghost-editor updated: $before -> $after. Start a new Claude Code or Codex session so it loads the new version."; fi
