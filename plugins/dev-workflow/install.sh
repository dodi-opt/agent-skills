#!/usr/bin/env bash
# Installs the dev-workflow skills into your personal Claude Code skills directory.
# Usage: ./install.sh            (installs to ~/.claude/skills)
#        ./install.sh /path/to/project   (installs to <project>/.claude/skills)
set -e
TARGET="${1:-$HOME}/.claude/skills"
mkdir -p "$TARGET"
SRC="$(cd "$(dirname "$0")" && pwd)/skills"
for skill in dev feature-research codebase-planning plan-driven-implementation; do
  rm -rf "$TARGET/$skill"
  cp -r "$SRC/$skill" "$TARGET/$skill"
  echo "installed: $TARGET/$skill"
done
echo ""
echo "Done. Open Claude Code and type /dev to start the workflow."
