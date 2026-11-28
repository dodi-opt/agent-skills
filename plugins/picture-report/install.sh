#!/usr/bin/env bash
# Installs the picture-report skill into your personal Claude Code skills directory.
# Usage: ./install.sh            (installs to ~/.claude/skills)
#        ./install.sh /path/to/project   (installs to <project>/.claude/skills)
set -e
TARGET="${1:-$HOME}/.claude/skills"
mkdir -p "$TARGET"
SRC="$(cd "$(dirname "$0")" && pwd)/skills"
for skill in picture-report; do
  rm -rf "$TARGET/$skill"
  cp -r "$SRC/$skill" "$TARGET/$skill"
  echo "installed: $TARGET/$skill"
done
echo ""
echo "Done. Open Claude Code and ask: picture-report로 ○○ 설명 자료 만들어줘"
