#!/bin/bash
# Make the skills in this checkout visible to Claude Code and Codex (safe to run again; run after every install or update):
#   ~/.claude/skills/zernio-publish and ~/.agents/skills/zernio-publish -> skills/zernio (publishing, its own trigger words)
#   ~/.codex/skills/ghost-editor -> this checkout, when Codex is installed
# A path that already holds something else is left unchanged and reported.
S="$(cd "$(dirname "$0")/.." && pwd)"
link() {   # link <target> <path>
  mkdir -p "$(dirname "$2")"
  if [ ! -e "$2" ] && [ ! -L "$2" ]; then ln -s "$1" "$2"
  elif [ -L "$2" ] && [ ! -e "$2" ]; then ln -sfn "$1" "$2"      # a dangling link from an older install
  fi
  if [ "$2" -ef "$1" ]; then echo "ok    $2"; else echo "kept  $2 (holds something else; not changed)"; fi
}
link "$S/skills/zernio" "$HOME/.claude/skills/zernio-publish"
link "$S/skills/zernio" "$HOME/.agents/skills/zernio-publish"
if command -v codex >/dev/null 2>&1 || [ -d "$HOME/.codex" ]; then
  [ "$S" -ef "$HOME/.claude/skills/ghost-editor" ] && link "$S" "$HOME/.codex/skills/ghost-editor"
fi
exit 0
