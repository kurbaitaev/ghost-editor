#!/bin/bash
# One line when this ghost-editor checkout is older than GitHub, else nothing. Asks GitHub at most every 12 hours
# (answer cached in .git/ghost-editor-update-check); silent offline. Never changes the checkout: update.sh does that.
#   bash ~/.claude/skills/ghost-editor/scripts/update_check.sh [--now]
S="$(cd "$(dirname "$0")/.." && pwd)"
case "$S" in */.claude/plugins/*) [ "$(basename "$0")" = update.sh ] && echo "Installed as a Claude Code plugin: update with /plugin instead."; exit 0;; esac
cd "$S" 2>/dev/null && [ -d .git ] || exit 0
cache=".git/ghost-editor-update-check"
now=$(date +%s)
if [ "$1" != "--now" ] && [ -f "$cache" ] && [ $((now - $(stat -f %m "$cache" 2>/dev/null || stat -c %Y "$cache" 2>/dev/null || echo 0))) -lt 43200 ]; then
  remote="$(cat "$cache")"
else
  branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null)"
  remote="$(perl -e 'alarm 8; exec @ARGV' git ls-remote origin "refs/heads/$branch" 2>/dev/null | cut -f1)"
  [ -n "$remote" ] || exit 0
  echo "$remote" > "$cache"
fi
[ -n "$remote" ] || exit 0
if [ "$(git rev-parse HEAD)" = "$remote" ] || git merge-base --is-ancestor "$remote" HEAD 2>/dev/null; then exit 0; fi
echo "ghost-editor update available: this copy ($(git describe --tags --always 2>/dev/null)) is older than GitHub. Update with: bash \"$S/scripts/update.sh\" (then start a new session)"
